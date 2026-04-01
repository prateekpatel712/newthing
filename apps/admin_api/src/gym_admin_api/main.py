"""FastAPI entry point for the admin API."""

from __future__ import annotations

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse
from gym_common import UnauthorizedError, UserRole, build_default_service
from gym_common.auth import parse_role, require_bearer_token, require_role
from gym_schemas import (
    BookingConfirmation,
    BusinessProfile,
    ConversationSummary,
    DailyMetrics,
    FAQAnswer,
    Lead,
    Offer,
    StaffTask,
    WeeklyDigest,
)

from gym_admin_api.config import AdminApiSettings, get_settings


def create_app(settings: AdminApiSettings | None = None) -> FastAPI:
    """Create the admin API."""

    resolved_settings = settings or get_settings()
    service = build_default_service()
    app = FastAPI(title="Gym Growth Admin API", version="0.1.0")

    @app.exception_handler(UnauthorizedError)
    async def unauthorized_handler(_: Request, error: UnauthorizedError) -> JSONResponse:
        """Translate auth failures into JSON responses."""

        return JSONResponse(
            status_code=error.status_code,
            content={"error": error.error_code, "message": error.message},
        )

    def authenticate(request: Request, x_role: str | None) -> UserRole:
        """Validate bearer token and parse the caller role."""

        require_bearer_token(
            request.headers.get("Authorization"),
            resolved_settings.admin_api_bearer,
        )
        return parse_role(x_role)

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        """Return a simple health response."""

        return {"status": "ok"}

    @app.get("/v1/leads")
    async def list_leads(
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> list[Lead]:
        """Return leads."""

        authenticate(request, x_role)
        return service.list_leads()

    @app.get("/v1/conversation-summaries")
    async def list_conversation_summaries(
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> list[ConversationSummary]:
        """Return conversation summaries."""

        authenticate(request, x_role)
        return service.list_conversation_summaries()

    @app.get("/v1/bookings")
    async def list_bookings(
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> list[BookingConfirmation]:
        """Return bookings."""

        authenticate(request, x_role)
        return service.list_bookings()

    @app.get("/v1/staff-tasks")
    async def list_staff_tasks(
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> list[StaffTask]:
        """Return staff tasks."""

        authenticate(request, x_role)
        return service.list_staff_tasks()

    @app.get("/v1/metrics/daily")
    async def list_daily_metrics(
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> list[DailyMetrics]:
        """Return daily metrics."""

        authenticate(request, x_role)
        return service.list_daily_metrics()

    @app.get("/v1/metrics/weekly")
    async def list_weekly_metrics(
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> list[WeeklyDigest]:
        """Return weekly metrics."""

        authenticate(request, x_role)
        return service.list_weekly_digests()

    @app.put("/v1/faq", response_model=FAQAnswer)
    async def upsert_faq(
        answer: FAQAnswer,
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> FAQAnswer:
        """Store approved FAQ content."""

        role = authenticate(request, x_role)
        require_role(role, {UserRole.OWNER, UserRole.MANAGER})
        return service.upsert_faq_answer(answer)

    @app.put("/v1/offers", response_model=Offer)
    async def upsert_offer(
        offer: Offer,
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> Offer:
        """Store an approved offer."""

        role = authenticate(request, x_role)
        require_role(role, {UserRole.OWNER, UserRole.MANAGER})
        return service.upsert_offer(offer)

    @app.put("/v1/business-profile", response_model=BusinessProfile)
    async def upsert_business_profile(
        profile: BusinessProfile,
        request: Request,
        x_role: str | None = Header(default=None),
    ) -> BusinessProfile:
        """Store the business profile."""

        role = authenticate(request, x_role)
        require_role(role, {UserRole.OWNER, UserRole.MANAGER})
        return service.upsert_business_profile(profile)

    return app


app = create_app()
