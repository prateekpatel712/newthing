"""Service-layer tests."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from gym_common import GymOpsService, NotFoundError, PolicyViolationError
from gym_schemas import EXAMPLE_BOOKING_REQUEST, EXAMPLE_LEAD, EXAMPLE_SUMMARY, LeadStage


def test_create_trial_booking_updates_state(service: GymOpsService, now: datetime) -> None:
    """Booking creation should persist booking and update lead stage."""

    request = EXAMPLE_BOOKING_REQUEST.model_copy(update={"requested_at": now})
    booking = service.create_trial_booking(request)
    assert booking.lead_id == request.lead_id
    history = service.search_lead_history(lead_id=request.lead_id)
    assert history is not None
    assert history.lead.stage is LeadStage.TRIAL_BOOKED


def test_queue_whatsapp_reply_respects_policy(service: GymOpsService, now: datetime) -> None:
    """Free-form replies should be blocked outside policy."""

    with pytest.raises(PolicyViolationError):
        service.queue_whatsapp_reply(
            lead_id="lead_002",
            message_body="Checking in",
            now=now,
        )


def test_queue_whatsapp_template_succeeds_outside_window(
    service: GymOpsService,
    now: datetime,
) -> None:
    """Approved templates should be queueable outside the service window."""

    decision = service.queue_whatsapp_template(
        lead_id="lead_002",
        template_name="followup_nudge",
        now=now,
    )
    assert decision.allowed
    assert decision.queued_message_id is not None


def test_queue_whatsapp_reply_succeeds_inside_window_with_elapsed_cadence(
    service: GymOpsService,
    now: datetime,
) -> None:
    """Inside-window free-form sends should succeed when cadence allows."""

    lead = EXAMPLE_LEAD.model_copy(update={"last_outbound_at": now - timedelta(hours=7)})
    service.repositories.leads.upsert(lead)
    decision = service.queue_whatsapp_reply(
        lead_id=lead.lead_id,
        message_body="Here are the evening trial options.",
        now=now,
    )
    assert decision.allowed
    assert decision.queued_message_id is not None


def test_create_staff_task_is_stored(service: GymOpsService, now: datetime) -> None:
    """Created staff tasks should be visible from the task list."""

    task = service.create_staff_task(
        branch_id="branch_delhi",
        lead_id="lead_001",
        title="Call lead",
        due_at=now + timedelta(hours=2),
        note="Handle pricing exception manually.",
    )
    assert task in service.list_staff_tasks()


def test_log_conversation_summary_is_stored(service: GymOpsService) -> None:
    """Conversation summaries should be persisted."""

    summary = EXAMPLE_SUMMARY.model_copy(update={"summary_id": "summary_new"})
    stored = service.log_conversation_summary(summary)
    assert stored.summary_id == "summary_new"
    assert any(item.summary_id == "summary_new" for item in service.list_conversation_summaries())


def test_missing_lead_raises_not_found(service: GymOpsService, now: datetime) -> None:
    """Missing lead IDs should raise a typed not-found error."""

    with pytest.raises(NotFoundError):
        service.set_lead_stage("missing", LeadStage.QUALIFIED, now=now)
