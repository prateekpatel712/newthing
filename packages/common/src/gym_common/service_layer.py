"""Business-rule service layer used by APIs, jobs, and MCP tools."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import TypeVar
from uuid import uuid4

from gym_schemas import (
    AlertSeverity,
    BookingConfirmation,
    BookingRequest,
    BookingStatus,
    BusinessProfile,
    ClassSlot,
    ConversationSummary,
    DailyMetrics,
    FAQAnswer,
    FollowupPlan,
    HumanEscalation,
    Lead,
    LeadHistory,
    LeadStage,
    MembershipPlan,
    Offer,
    PolicyDecision,
    PolicyDeliveryMode,
    StaffTask,
    TaskStatus,
    WeeklyDigest,
)

from gym_common.errors import ConflictError, NotFoundError, PolicyViolationError
from gym_common.logging_utils import get_logger, log_event
from gym_common.policy import evaluate_whatsapp_policy
from gym_common.repositories import RepositoryBundle, build_seed_repositories
from gym_common.retry import retry_sync

TWrite = TypeVar("TWrite")


def _new_id(prefix: str) -> str:
    """Generate a stable prefixed identifier."""

    return f"{prefix}_{uuid4().hex[:10]}"


@dataclass
class GymOpsService:
    """Shared service layer implementing business reads and writes."""

    repositories: RepositoryBundle
    retry_attempts: int = 3
    logger_name: str = "gym_common.service"

    @property
    def logger(self) -> logging.Logger:
        """Return the lazily configured logger."""

        return get_logger(self.logger_name)

    def _write(self, operation_name: str, func: Callable[[], TWrite]) -> TWrite:
        """Run a write operation with logging and retries."""

        log_event(self.logger, f"{operation_name}.start")
        result = retry_sync(
            operation_name,
            func,
            logger=self.logger,
            attempts=self.retry_attempts,
        )
        log_event(self.logger, f"{operation_name}.success")
        return result

    def get_business_profile(self, branch_id: str | None = None) -> BusinessProfile:
        """Return the active business profile."""

        profile = self.repositories.business_profiles.get(branch_id)
        if profile is None:
            raise NotFoundError("Business profile not found.")
        return profile

    def upsert_business_profile(self, profile: BusinessProfile) -> BusinessProfile:
        """Store the business profile."""

        return self._write(
            "upsert_business_profile",
            lambda: self.repositories.business_profiles.upsert(profile),
        )

    def list_membership_plans(self, branch_id: str | None = None) -> list[MembershipPlan]:
        """Return active membership plans."""

        return self.repositories.plans.list(branch_id)

    def get_class_schedule(self, branch_id: str | None = None) -> list[ClassSlot]:
        """Return class slots for a branch."""

        return self.repositories.schedule.list(branch_id)

    def find_available_trial_slots(
        self,
        branch_id: str,
        on_date: date | None = None,
    ) -> list[ClassSlot]:
        """Return available trial-eligible slots with open capacity."""

        slots = [
            slot
            for slot in self.repositories.schedule.list(branch_id)
            if slot.is_trial_eligible and slot.booked_count < slot.capacity
        ]
        if on_date is not None:
            slots = [slot for slot in slots if slot.start_at.date() == on_date]
        return slots[:3]

    def get_faq_answer(self, question: str) -> FAQAnswer | None:
        """Return the best approved FAQ answer."""

        return self.repositories.faqs.search(question)

    def upsert_faq_answer(self, answer: FAQAnswer) -> FAQAnswer:
        """Store approved FAQ content."""

        return self._write("upsert_faq_answer", lambda: self.repositories.faqs.upsert(answer))

    def list_leads(self) -> list[Lead]:
        """Return all leads."""

        return self.repositories.leads.list()

    def search_lead_history(
        self,
        *,
        phone_number: str | None = None,
        lead_id: str | None = None,
    ) -> LeadHistory | None:
        """Return the stored lead history by ID or phone number."""

        lead = None
        if lead_id is not None:
            lead = self.repositories.leads.get(lead_id)
        elif phone_number is not None:
            lead = self.repositories.leads.get_by_phone(phone_number)
        if lead is None:
            return None
        return LeadHistory(
            lead=lead,
            conversation_summaries=self.repositories.conversations.list_by_lead(lead.lead_id),
            bookings=self.repositories.bookings.list_by_lead(lead.lead_id),
        )

    def create_or_update_lead(self, lead: Lead) -> Lead:
        """Create or update a lead record."""

        return self._write("create_or_update_lead", lambda: self.repositories.leads.upsert(lead))

    def set_lead_stage(self, lead_id: str, stage: LeadStage, *, now: datetime) -> Lead:
        """Update the stage of an existing lead."""

        lead = self.repositories.leads.get(lead_id)
        if lead is None:
            raise NotFoundError("Lead not found.")

        def operation() -> Lead:
            updated = lead.model_copy(update={"stage": stage, "last_outbound_at": now})
            return self.repositories.leads.upsert(updated)

        return self._write("set_lead_stage", operation)

    def create_trial_booking(self, request: BookingRequest) -> BookingConfirmation:
        """Create a new trial booking with capacity checks."""

        lead = self.repositories.leads.get(request.lead_id)
        if lead is None:
            raise NotFoundError("Lead not found.")
        slot = self.repositories.schedule.get(request.slot_id)
        if slot is None:
            raise NotFoundError("Slot not found.")
        if not slot.is_trial_eligible:
            raise PolicyViolationError("Selected slot is not trial eligible.")
        if slot.booked_count >= slot.capacity:
            raise ConflictError("Selected slot is already full.")

        def operation() -> BookingConfirmation:
            updated_slot = slot.model_copy(update={"booked_count": slot.booked_count + 1})
            self.repositories.schedule.update(updated_slot)
            booking = BookingConfirmation(
                booking_id=_new_id("booking"),
                lead_id=request.lead_id,
                branch_id=request.branch_id,
                slot_id=request.slot_id,
                status=BookingStatus.BOOKED,
                scheduled_for=slot.start_at,
                confirmation_message=(
                    f"Your trial is booked for {slot.start_at.strftime('%d %b %Y %I:%M %p')}."
                ),
            )
            self.repositories.bookings.create(booking)
            updated_lead = lead.model_copy(
                update={"stage": LeadStage.TRIAL_BOOKED, "last_outbound_at": request.requested_at}
            )
            self.repositories.leads.upsert(updated_lead)
            return booking

        return self._write("create_trial_booking", operation)

    def list_bookings(self) -> list[BookingConfirmation]:
        """Return all bookings."""

        return self.repositories.bookings.list()

    def create_staff_task(
        self,
        *,
        branch_id: str,
        title: str,
        due_at: datetime,
        note: str,
        lead_id: str | None = None,
    ) -> StaffTask:
        """Create and store a staff follow-up task."""

        task = StaffTask(
            task_id=_new_id("task"),
            branch_id=branch_id,
            lead_id=lead_id,
            title=title,
            due_at=due_at,
            note=note,
            status=TaskStatus.OPEN,
        )
        return self._write("create_staff_task", lambda: self.repositories.tasks.create(task))

    def list_staff_tasks(self) -> list[StaffTask]:
        """Return all staff tasks."""

        return self.repositories.tasks.list()

    def log_conversation_summary(self, summary: ConversationSummary) -> ConversationSummary:
        """Store a conversation summary."""

        return self._write(
            "log_conversation_summary",
            lambda: self.repositories.conversations.create(summary),
        )

    def list_conversation_summaries(self) -> list[ConversationSummary]:
        """Return all conversation summaries."""

        return self.repositories.conversations.list()

    def queue_whatsapp_reply(
        self,
        *,
        lead_id: str,
        message_body: str,
        now: datetime,
    ) -> PolicyDecision:
        """Queue a free-form WhatsApp reply if policy allows it."""

        lead = self.repositories.leads.get(lead_id)
        if lead is None:
            raise NotFoundError("Lead not found.")
        profile = self.get_business_profile(lead.branch_id)
        decision = evaluate_whatsapp_policy(lead, profile, now=now)
        if not decision.allowed or decision.delivery_mode is not PolicyDeliveryMode.FREEFORM:
            raise PolicyViolationError(decision.reason)

        def operation() -> PolicyDecision:
            queued = decision.model_copy(update={"queued_message_id": _new_id("msg")})
            updated_lead = lead.model_copy(update={"last_outbound_at": now})
            self.repositories.leads.upsert(updated_lead)
            self.repositories.messages.create(queued)
            log_event(self.logger, "queue_whatsapp_reply.payload", message_body=message_body)
            return queued

        return self._write("queue_whatsapp_reply", operation)

    def queue_whatsapp_template(
        self,
        *,
        lead_id: str,
        template_name: str,
        now: datetime,
    ) -> PolicyDecision:
        """Queue an approved WhatsApp template if policy allows it."""

        lead = self.repositories.leads.get(lead_id)
        if lead is None:
            raise NotFoundError("Lead not found.")
        profile = self.get_business_profile(lead.branch_id)
        decision = evaluate_whatsapp_policy(
            lead,
            profile,
            now=now,
            template_name=template_name,
        )
        if not decision.allowed or decision.delivery_mode is not PolicyDeliveryMode.TEMPLATE:
            raise PolicyViolationError(decision.reason)

        def operation() -> PolicyDecision:
            queued = decision.model_copy(update={"queued_message_id": _new_id("msg")})
            updated_lead = lead.model_copy(update={"last_outbound_at": now})
            self.repositories.leads.upsert(updated_lead)
            self.repositories.messages.create(queued)
            return queued

        return self._write("queue_whatsapp_template", operation)

    def write_daily_metrics(self, metrics: DailyMetrics) -> DailyMetrics:
        """Store a daily metrics snapshot."""

        return self._write(
            "write_daily_metrics",
            lambda: self.repositories.metrics.write_daily(metrics),
        )

    def write_weekly_digest(self, digest: WeeklyDigest) -> WeeklyDigest:
        """Store a weekly digest."""

        return self._write(
            "write_weekly_digest",
            lambda: self.repositories.metrics.write_weekly(digest),
        )

    def list_daily_metrics(self) -> list[DailyMetrics]:
        """Return stored daily metrics."""

        return self.repositories.metrics.list_daily()

    def list_weekly_digests(self) -> list[WeeklyDigest]:
        """Return stored weekly digests."""

        return self.repositories.metrics.list_weekly()

    def list_offers(self) -> list[Offer]:
        """Return configured offers."""

        return self.repositories.offers.list()

    def upsert_offer(self, offer: Offer) -> Offer:
        """Store an approved offer."""

        return self._write("upsert_offer", lambda: self.repositories.offers.upsert(offer))

    def build_human_escalation(
        self,
        *,
        lead_id: str | None,
        reason: str,
        summary: str,
        priority: AlertSeverity = AlertSeverity.MEDIUM,
        now: datetime | None = None,
    ) -> HumanEscalation:
        """Create a typed human escalation object."""

        return HumanEscalation(
            escalation_id=_new_id("esc"),
            lead_id=lead_id,
            reason=reason,
            summary=summary,
            priority=priority,
            created_at=now or datetime.now(UTC),
        )

    def build_followup_plan(
        self,
        *,
        lead: Lead,
        now: datetime,
        template_name: str | None = None,
    ) -> FollowupPlan:
        """Create a typed follow-up plan based on messaging policy."""

        profile = self.get_business_profile(lead.branch_id)
        decision = evaluate_whatsapp_policy(lead, profile, now=now, template_name=template_name)
        if not decision.allowed:
            raise PolicyViolationError(decision.reason)
        return FollowupPlan(
            lead_id=lead.lead_id,
            stage=lead.stage,
            next_contact_at=now + timedelta(hours=12),
            delivery_mode=decision.delivery_mode,
            cadence_hours=12,
            reason=decision.reason,
            message_body=(
                "Checking in with the trial options we discussed."
                if decision.delivery_mode is PolicyDeliveryMode.FREEFORM
                else None
            ),
            template_name=decision.template_name,
        )


def build_default_service(now: datetime | None = None) -> GymOpsService:
    """Return a service with deterministic seeded repositories."""

    return GymOpsService(repositories=build_seed_repositories(now))
