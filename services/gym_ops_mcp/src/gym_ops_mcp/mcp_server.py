"""FastMCP server and FastAPI wrapper for gym_ops."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from gym_common import (
    DomainError,
    GymOpsService,
    UnauthorizedError,
    build_default_service,
    log_event,
    set_correlation_id,
)
from gym_common.auth import require_bearer_token
from gym_common.logging_utils import get_logger
from gym_schemas import (
    BookingConfirmation,
    BookingRequest,
    BusinessProfile,
    ClassSlot,
    ConversationSummary,
    DailyMetrics,
    FAQAnswer,
    Lead,
    LeadHistory,
    LeadStage,
    MembershipPlan,
    PolicyDecision,
    StaffTask,
)
from mcp.server.fastmcp import FastMCP
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from starlette.types import ASGIApp

from gym_ops_mcp.config import GymOpsMcpSettings, get_settings


class BearerAuthMiddleware(BaseHTTPMiddleware):
    """Protect the MCP endpoint with a static bearer token."""

    def __init__(self, app: ASGIApp, *, expected_token: str) -> None:
        """Store the expected bearer token."""

        super().__init__(app)
        self.expected_token = expected_token

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Validate the bearer token for MCP requests."""

        if request.url.path.startswith("/mcp"):
            try:
                require_bearer_token(request.headers.get("Authorization"), self.expected_token)
            except UnauthorizedError as error:
                return JSONResponse(
                    status_code=error.status_code,
                    content={"error": error.error_code, "message": error.message},
                )
        return await call_next(request)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Attach correlation IDs and log request and response metadata."""

    def __init__(self, app: ASGIApp) -> None:
        """Initialize middleware logger."""

        super().__init__(app)
        self.logger = get_logger("gym_ops_mcp.http")

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Log request and response metadata."""

        correlation_id = set_correlation_id(request.headers.get("X-Correlation-ID"))
        log_event(
            self.logger,
            "request",
            method=request.method,
            path=request.url.path,
            correlation_id=correlation_id,
        )
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        log_event(
            self.logger,
            "response",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            correlation_id=correlation_id,
        )
        return response


class GymOpsToolHandler:
    """Typed MCP tool implementations."""

    def __init__(self, service: GymOpsService) -> None:
        """Store the shared business service."""

        self.service = service

    def get_business_profile(self, branch_id: str | None = None) -> BusinessProfile:
        """Return the business profile for the requested branch."""

        return self.service.get_business_profile(branch_id)

    def list_membership_plans(self, branch_id: str | None = None) -> list[MembershipPlan]:
        """Return approved membership plans."""

        return self.service.list_membership_plans(branch_id)

    def get_class_schedule(self, branch_id: str | None = None) -> list[ClassSlot]:
        """Return the class schedule for a branch."""

        return self.service.get_class_schedule(branch_id)

    def find_available_trial_slots(
        self,
        branch_id: str,
        on_date: date | None = None,
    ) -> list[ClassSlot]:
        """Return the first available trial slots for a branch."""

        return self.service.find_available_trial_slots(branch_id, on_date)

    def get_faq_answer(self, question: str) -> FAQAnswer | None:
        """Return an approved FAQ answer for a question."""

        return self.service.get_faq_answer(question)

    def search_lead_history(
        self,
        phone_number: str | None = None,
        lead_id: str | None = None,
    ) -> LeadHistory | None:
        """Return lead history by phone number or lead ID."""

        return self.service.search_lead_history(phone_number=phone_number, lead_id=lead_id)

    def create_or_update_lead(self, lead: Lead) -> Lead:
        """Create or update a lead."""

        return self.service.create_or_update_lead(lead)

    def set_lead_stage(self, lead_id: str, stage: LeadStage) -> Lead:
        """Update the lead stage."""

        return self.service.set_lead_stage(lead_id, stage, now=datetime.now(UTC))

    def create_trial_booking(self, request: BookingRequest) -> BookingConfirmation:
        """Create a trial booking."""

        return self.service.create_trial_booking(request)

    def create_staff_task(
        self,
        branch_id: str,
        title: str,
        due_at: datetime,
        note: str,
        lead_id: str | None = None,
    ) -> StaffTask:
        """Create a staff task."""

        return self.service.create_staff_task(
            branch_id=branch_id,
            title=title,
            due_at=due_at,
            note=note,
            lead_id=lead_id,
        )

    def queue_whatsapp_reply(self, lead_id: str, message_body: str) -> PolicyDecision:
        """Queue a free-form WhatsApp reply."""

        return self.service.queue_whatsapp_reply(
            lead_id=lead_id,
            message_body=message_body,
            now=datetime.now(UTC),
        )

    def queue_whatsapp_template(self, lead_id: str, template_name: str) -> PolicyDecision:
        """Queue an approved WhatsApp template."""

        return self.service.queue_whatsapp_template(
            lead_id=lead_id,
            template_name=template_name,
            now=datetime.now(UTC),
        )

    def log_conversation_summary(self, summary: ConversationSummary) -> ConversationSummary:
        """Store a conversation summary."""

        return self.service.log_conversation_summary(summary)

    def write_daily_metrics(self, metrics: DailyMetrics) -> DailyMetrics:
        """Store daily metrics."""

        return self.service.write_daily_metrics(metrics)


def register_tools(mcp: FastMCP, handler: GymOpsToolHandler) -> None:
    """Register all required gym_ops tools."""

    mcp.tool(name="get_business_profile")(handler.get_business_profile)
    mcp.tool(name="list_membership_plans")(handler.list_membership_plans)
    mcp.tool(name="get_class_schedule")(handler.get_class_schedule)
    mcp.tool(name="find_available_trial_slots")(handler.find_available_trial_slots)
    mcp.tool(name="get_faq_answer")(handler.get_faq_answer)
    mcp.tool(name="search_lead_history")(handler.search_lead_history)
    mcp.tool(name="create_or_update_lead")(handler.create_or_update_lead)
    mcp.tool(name="set_lead_stage")(handler.set_lead_stage)
    mcp.tool(name="create_trial_booking")(handler.create_trial_booking)
    mcp.tool(name="create_staff_task")(handler.create_staff_task)
    mcp.tool(name="queue_whatsapp_reply")(handler.queue_whatsapp_reply)
    mcp.tool(name="queue_whatsapp_template")(handler.queue_whatsapp_template)
    mcp.tool(name="log_conversation_summary")(handler.log_conversation_summary)
    mcp.tool(name="write_daily_metrics")(handler.write_daily_metrics)


def create_app(
    service: GymOpsService | None = None,
    settings: GymOpsMcpSettings | None = None,
) -> FastAPI:
    """Create the MCP FastAPI app."""

    resolved_settings = settings or get_settings()
    resolved_service = service or build_default_service()
    handler = GymOpsToolHandler(resolved_service)
    mcp = FastMCP(
        name="gym_ops",
        instructions="Gym business operations tools with policy-guarded writes.",
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
    )
    register_tools(mcp, handler)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with mcp.session_manager.run():
            yield

    app = FastAPI(
        title="Gym Ops MCP",
        version="0.1.0",
        lifespan=lifespan,
        middleware=[
            Middleware(RequestLoggingMiddleware),
            Middleware(BearerAuthMiddleware, expected_token=resolved_settings.gym_ops_bearer),
        ],
    )

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, error: DomainError) -> JSONResponse:
        """Translate domain errors into JSON responses."""

        return JSONResponse(
            status_code=error.status_code,
            content={"error": error.error_code, "message": error.message},
        )

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        """Return a simple health response."""

        return {"status": "ok"}

    app.mount("/mcp", mcp.streamable_http_app())
    return app
