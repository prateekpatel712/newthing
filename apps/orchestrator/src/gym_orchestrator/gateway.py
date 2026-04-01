"""Gateway interface for accessing gym_ops data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Protocol

from gym_common import GymOpsService
from gym_schemas import (
    BookingConfirmation,
    BookingRequest,
    BusinessProfile,
    ClassSlot,
    FAQAnswer,
    LeadHistory,
    LeadStage,
)


class GymOpsGateway(Protocol):
    """Read and write operations the orchestrator depends on."""

    def get_business_profile(self, branch_id: str) -> BusinessProfile:
        """Return the branch business profile."""

    def get_faq_answer(self, question: str) -> FAQAnswer | None:
        """Return the best FAQ answer for the message."""

    def search_lead_history(
        self,
        phone_number: str | None,
        lead_id: str | None,
    ) -> LeadHistory | None:
        """Return lead history if the lead already exists."""

    def find_available_trial_slots(
        self,
        branch_id: str,
        on_date: date | None = None,
    ) -> list[ClassSlot]:
        """Return open trial slots."""

    def create_trial_booking(self, request: BookingRequest) -> BookingConfirmation:
        """Create a trial booking."""

    def set_lead_stage(self, lead_id: str, stage: LeadStage) -> None:
        """Update lead stage after a successful action."""


@dataclass
class LocalGymOpsGateway:
    """Gateway backed by the in-memory shared service layer."""

    service: GymOpsService

    def get_business_profile(self, branch_id: str) -> BusinessProfile:
        """Return the branch business profile."""

        return self.service.get_business_profile(branch_id)

    def get_faq_answer(self, question: str) -> FAQAnswer | None:
        """Return the best FAQ answer."""

        return self.service.get_faq_answer(question)

    def search_lead_history(
        self,
        phone_number: str | None,
        lead_id: str | None,
    ) -> LeadHistory | None:
        """Return lead history if available."""

        return self.service.search_lead_history(phone_number=phone_number, lead_id=lead_id)

    def find_available_trial_slots(
        self,
        branch_id: str,
        on_date: date | None = None,
    ) -> list[ClassSlot]:
        """Return available trial slots."""

        return self.service.find_available_trial_slots(branch_id, on_date)

    def create_trial_booking(self, request: BookingRequest) -> BookingConfirmation:
        """Create a new booking."""

        return self.service.create_trial_booking(request)

    def set_lead_stage(self, lead_id: str, stage: LeadStage) -> None:
        """Update lead stage without returning the result."""

        self.service.set_lead_stage(lead_id, stage, now=requested_now())


def requested_now() -> datetime:
    """Return a timezone-aware current UTC timestamp."""

    return datetime.now(UTC)
