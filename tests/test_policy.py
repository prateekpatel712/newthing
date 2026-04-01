"""Policy enforcement tests."""

from __future__ import annotations

from datetime import datetime, timedelta

from gym_common.policy import evaluate_whatsapp_policy
from gym_schemas import EXAMPLE_LEAD, EXAMPLE_PROFILE, PolicyDeliveryMode


def test_opt_out_blocks_whatsapp(now: datetime) -> None:
    """Opted-out leads should be blocked immediately."""

    lead = EXAMPLE_LEAD.model_copy(update={"whatsapp_opt_in": False})
    decision = evaluate_whatsapp_policy(lead, EXAMPLE_PROFILE, now=now)
    assert not decision.allowed
    assert decision.delivery_mode is PolicyDeliveryMode.BLOCKED


def test_inside_window_allows_freeform(now: datetime) -> None:
    """Inside the customer-service window, free-form should be allowed."""

    lead = EXAMPLE_LEAD.model_copy(update={"last_outbound_at": now - timedelta(hours=8)})
    decision = evaluate_whatsapp_policy(lead, EXAMPLE_PROFILE, now=now)
    assert decision.allowed
    assert decision.delivery_mode is PolicyDeliveryMode.FREEFORM


def test_outside_window_requires_template(now: datetime) -> None:
    """Outside the window without a template should be blocked."""

    lead = EXAMPLE_LEAD.model_copy(
        update={
            "last_inbound_at": now - timedelta(hours=30),
            "last_outbound_at": None,
        }
    )
    decision = evaluate_whatsapp_policy(lead, EXAMPLE_PROFILE, now=now)
    assert not decision.allowed
    assert "template" in decision.reason.lower()


def test_outside_window_allows_approved_template(now: datetime) -> None:
    """Outside the window, approved templates should be allowed."""

    lead = EXAMPLE_LEAD.model_copy(
        update={
            "last_inbound_at": now - timedelta(hours=30),
            "last_outbound_at": None,
        }
    )
    decision = evaluate_whatsapp_policy(
        lead,
        EXAMPLE_PROFILE,
        now=now,
        template_name="followup_nudge",
    )
    assert decision.allowed
    assert decision.delivery_mode is PolicyDeliveryMode.TEMPLATE


def test_cadence_limit_blocks_repeat_message(now: datetime) -> None:
    """Recently contacted leads should be blocked by cadence rules."""

    lead = EXAMPLE_LEAD.model_copy(update={"last_outbound_at": now - timedelta(hours=1)})
    decision = evaluate_whatsapp_policy(lead, EXAMPLE_PROFILE, now=now)
    assert not decision.allowed
    assert "cadence" in decision.reason.lower()
