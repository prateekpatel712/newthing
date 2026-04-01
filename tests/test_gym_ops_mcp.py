"""MCP server and tool handler tests."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from gym_common import GymOpsService, PolicyViolationError
from gym_ops_mcp.mcp_server import GymOpsToolHandler
from gym_schemas import (
    EXAMPLE_BOOKING_REQUEST,
    EXAMPLE_DAILY_METRICS,
    EXAMPLE_LEAD,
    EXAMPLE_SUMMARY,
    LeadStage,
)


def test_mcp_healthz_is_public(mcp_app: TestClient) -> None:
    """Health endpoint should be reachable without auth."""

    response = mcp_app.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_mcp_auth_blocks_unauthorized_requests(mcp_app: TestClient) -> None:
    """MCP endpoint should require the configured bearer token."""

    response = mcp_app.get("/mcp")
    assert response.status_code == 401


def test_mcp_tool_handler_covers_required_tools(
    tool_handler: GymOpsToolHandler,
    service: GymOpsService,
    now: datetime,
) -> None:
    """All required MCP tool handlers should be callable."""

    lead = EXAMPLE_LEAD.model_copy(update={"last_outbound_at": now - timedelta(hours=7)})
    service.repositories.leads.upsert(lead)

    assert tool_handler.get_business_profile().business_id == "biz_demo"
    assert len(tool_handler.list_membership_plans("branch_delhi")) >= 1
    assert len(tool_handler.get_class_schedule("branch_delhi")) >= 1
    assert len(tool_handler.find_available_trial_slots("branch_delhi")) >= 1
    assert tool_handler.get_faq_answer("What are your monthly fees?") is not None
    assert tool_handler.search_lead_history(lead_id="lead_001") is not None
    assert tool_handler.create_or_update_lead(lead).lead_id == "lead_001"
    assert tool_handler.set_lead_stage("lead_002", LeadStage.QUALIFIED).stage is LeadStage.QUALIFIED
    booking_request = EXAMPLE_BOOKING_REQUEST.model_copy(update={"requested_at": now})
    assert tool_handler.create_trial_booking(booking_request)
    assert tool_handler.create_staff_task(
        branch_id="branch_delhi",
        title="Call lead",
        due_at=now + timedelta(hours=2),
        note="Manual review",
        lead_id="lead_001",
    )
    service.repositories.leads.upsert(lead)
    lead_two = service.repositories.leads.get("lead_002")
    assert lead_two is not None
    service.repositories.leads.upsert(lead_two.model_copy(update={"last_outbound_at": None}))
    assert tool_handler.queue_whatsapp_reply("lead_001", "Here are your slot options.").allowed
    assert tool_handler.queue_whatsapp_template("lead_002", "followup_nudge").allowed
    assert tool_handler.log_conversation_summary(
        EXAMPLE_SUMMARY.model_copy(update={"summary_id": "summary_tool"})
    )
    assert tool_handler.write_daily_metrics(
        EXAMPLE_DAILY_METRICS.model_copy(update={"snapshot_id": "daily_tool"})
    )


def test_mcp_policy_rejection_is_explicit(tool_handler: GymOpsToolHandler) -> None:
    """Unsafe write attempts should raise typed policy errors."""

    with pytest.raises(PolicyViolationError):
        tool_handler.queue_whatsapp_reply("lead_002", "Checking in")
