"""Orchestrator tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from gym_schemas import EXAMPLE_INBOUND_EVENT, InboundEvent


def test_orchestrator_endpoint_requires_auth(orchestrator_app: TestClient) -> None:
    """Inbound endpoint should require the ingest bearer token."""

    response = orchestrator_app.post(
        "/v1/events/inbound",
        json=EXAMPLE_INBOUND_EVENT.model_dump(mode="json"),
    )
    assert response.status_code == 401


def test_orchestrator_faq_path(orchestrator_app: TestClient) -> None:
    """FAQ questions should return an FAQ answer outcome."""

    event = EXAMPLE_INBOUND_EVENT.model_copy(update={"message_text": "What are your monthly fees?"})
    response = orchestrator_app.post(
        "/v1/events/inbound",
        headers={"Authorization": "Bearer ingest-secret"},
        json=event.model_dump(mode="json"),
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "faq_answer"


def test_orchestrator_qualification_path(orchestrator_app: TestClient) -> None:
    """General intent messages should return a qualification result."""

    event = InboundEvent(
        event_id="event_qualification",
        channel=EXAMPLE_INBOUND_EVENT.channel,
        source=EXAMPLE_INBOUND_EVENT.source,
        received_at=EXAMPLE_INBOUND_EVENT.received_at,
        customer_name="New Prospect",
        phone_number="+919999000444",
        branch_id="branch_delhi",
        message_text="I want to lose weight and can come today evening.",
        lead_id=None,
        metadata={},
    )
    response = orchestrator_app.post(
        "/v1/events/inbound",
        headers={"Authorization": "Bearer ingest-secret"},
        json=event.model_dump(mode="json"),
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "qualification"


def test_orchestrator_booking_path(orchestrator_app: TestClient) -> None:
    """Trial-booking intent should return booking flow data."""

    event = EXAMPLE_INBOUND_EVENT.model_copy(update={"message_text": "Can I book a trial slot?"})
    response = orchestrator_app.post(
        "/v1/events/inbound",
        headers={"Authorization": "Bearer ingest-secret"},
        json=event.model_dump(mode="json"),
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "booking_flow"


def test_orchestrator_followup_path(orchestrator_app: TestClient) -> None:
    """Follow-up intent should return a typed follow-up plan."""

    event = EXAMPLE_INBOUND_EVENT.model_copy(
        update={
            "event_id": "event_followup",
            "lead_id": "lead_002",
            "phone_number": "+919999000222",
            "message_text": "Please follow up tomorrow.",
        }
    )
    response = orchestrator_app.post(
        "/v1/events/inbound",
        headers={"Authorization": "Bearer ingest-secret"},
        json=event.model_dump(mode="json"),
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "followup_plan"


def test_orchestrator_escalation_path(orchestrator_app: TestClient) -> None:
    """Out-of-policy messages should escalate to a human."""

    event = EXAMPLE_INBOUND_EVENT.model_copy(
        update={"message_text": "Can you give me a medical discount exception?"}
    )
    response = orchestrator_app.post(
        "/v1/events/inbound",
        headers={"Authorization": "Bearer ingest-secret"},
        json=event.model_dump(mode="json"),
    )
    assert response.status_code == 200
    assert response.json()["kind"] == "human_escalation"
