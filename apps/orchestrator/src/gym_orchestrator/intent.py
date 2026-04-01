"""Heuristics for inbound intent routing."""

from __future__ import annotations

from typing import Literal

from gym_schemas import InboundEvent, LeadHistory

IntentName = Literal["faq", "qualification", "booking", "followup", "escalation"]


def determine_intent(event: InboundEvent, history: LeadHistory | None) -> IntentName:
    """Determine the highest-confidence intent for an inbound event."""

    message = event.message_text.lower()
    if any(
        keyword in message
        for keyword in {"refund", "medical", "injury", "discount", "exception"}
    ):
        return "escalation"
    if any(keyword in message for keyword in {"trial", "slot", "book", "visit", "class time"}):
        return "booking"
    if any(
        keyword in message
        for keyword in {"later", "tomorrow", "callback", "remind", "follow up"}
    ):
        return "followup"
    if any(
        keyword in message
        for keyword in {
            "fees",
            "price",
            "timing",
            "open",
            "hours",
            "parking",
            "address",
            "personal training",
        }
    ):
        return "faq"
    if history is not None and history.lead.stage.value in {"qualified", "trial_offered"}:
        return "booking"
    return "qualification"
