"""Typed repository interfaces and in-memory implementations."""

from __future__ import annotations

import builtins
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Protocol

from gym_schemas import (
    EXAMPLE_BOOKING_CONFIRMATION,
    EXAMPLE_DAILY_METRICS,
    EXAMPLE_FAQ,
    EXAMPLE_LEAD,
    EXAMPLE_OFFER,
    EXAMPLE_PLAN,
    EXAMPLE_PROFILE,
    EXAMPLE_SLOT,
    EXAMPLE_SUMMARY,
    EXAMPLE_WEEKLY_DIGEST,
    BookingConfirmation,
    BusinessProfile,
    ClassSlot,
    ConversationSummary,
    DailyMetrics,
    FAQAnswer,
    Lead,
    LeadStage,
    MembershipPlan,
    Offer,
    PolicyDecision,
    StaffTask,
    TaskStatus,
    WeeklyDigest,
)


class BusinessProfileRepository(Protocol):
    """Business profile read and write contract."""

    def get(self, branch_id: str | None = None) -> BusinessProfile | None:
        """Return the business profile for a branch."""

    def upsert(self, profile: BusinessProfile) -> BusinessProfile:
        """Store a business profile."""


class LeadRepository(Protocol):
    """Lead repository contract."""

    def list(self) -> list[Lead]:
        """Return all leads."""

    def get(self, lead_id: str) -> Lead | None:
        """Return a lead by ID."""

    def get_by_phone(self, phone_number: str) -> Lead | None:
        """Return a lead by phone number."""

    def upsert(self, lead: Lead) -> Lead:
        """Store or replace a lead."""


class BookingRepository(Protocol):
    """Booking repository contract."""

    def list(self) -> list[BookingConfirmation]:
        """Return all bookings."""

    def list_by_lead(self, lead_id: str) -> builtins.list[BookingConfirmation]:
        """Return bookings for a lead."""

    def create(self, booking: BookingConfirmation) -> BookingConfirmation:
        """Store a booking."""


class FAQRepository(Protocol):
    """FAQ repository contract."""

    def search(self, question: str) -> FAQAnswer | None:
        """Search for an FAQ answer."""

    def upsert(self, answer: FAQAnswer) -> FAQAnswer:
        """Store an FAQ answer."""


class MembershipPlanRepository(Protocol):
    """Membership plan repository contract."""

    def list(self, branch_id: str | None = None) -> list[MembershipPlan]:
        """Return active plans for a branch."""


class ScheduleRepository(Protocol):
    """Class schedule repository contract."""

    def list(self, branch_id: str | None = None) -> list[ClassSlot]:
        """Return class slots for a branch."""

    def get(self, slot_id: str) -> ClassSlot | None:
        """Return a class slot by ID."""

    def update(self, slot: ClassSlot) -> ClassSlot:
        """Store an updated class slot."""


class ConversationRepository(Protocol):
    """Conversation summary repository contract."""

    def list(self) -> list[ConversationSummary]:
        """Return all summaries."""

    def list_by_lead(self, lead_id: str) -> builtins.list[ConversationSummary]:
        """Return summaries for a lead."""

    def create(self, summary: ConversationSummary) -> ConversationSummary:
        """Store a new conversation summary."""


class StaffTaskRepository(Protocol):
    """Staff task repository contract."""

    def list(self) -> list[StaffTask]:
        """Return staff tasks."""

    def create(self, task: StaffTask) -> StaffTask:
        """Store a new task."""


class MessageQueueRepository(Protocol):
    """Message queue repository contract."""

    def create(self, decision: PolicyDecision) -> PolicyDecision:
        """Queue a policy-approved outbound message."""

    def list(self) -> list[PolicyDecision]:
        """Return queued outbound messages."""


class MetricsRepository(Protocol):
    """Metrics repository contract."""

    def list_daily(self) -> list[DailyMetrics]:
        """Return daily metrics snapshots."""

    def write_daily(self, metrics: DailyMetrics) -> DailyMetrics:
        """Store daily metrics."""

    def list_weekly(self) -> list[WeeklyDigest]:
        """Return weekly digests."""

    def write_weekly(self, digest: WeeklyDigest) -> WeeklyDigest:
        """Store a weekly digest."""


class OfferRepository(Protocol):
    """Offer repository contract."""

    def list(self) -> list[Offer]:
        """Return configured offers."""

    def upsert(self, offer: Offer) -> Offer:
        """Store an offer."""


@dataclass
class InMemoryBusinessProfileRepository:
    """In-memory business profile store."""

    profiles: dict[str, BusinessProfile]

    def get(self, branch_id: str | None = None) -> BusinessProfile | None:
        """Return the first profile or the branch-specific one."""

        if branch_id is not None:
            return self.profiles.get(branch_id)
        return next(iter(self.profiles.values()), None)

    def upsert(self, profile: BusinessProfile) -> BusinessProfile:
        """Store a profile by branch ID."""

        self.profiles[profile.branch_id] = profile
        return profile


@dataclass
class InMemoryLeadRepository:
    """In-memory lead store."""

    leads: dict[str, Lead]

    def list(self) -> list[Lead]:
        """Return all leads sorted by creation time."""

        return sorted(self.leads.values(), key=lambda item: item.created_at, reverse=True)

    def get(self, lead_id: str) -> Lead | None:
        """Return a lead by ID."""

        return self.leads.get(lead_id)

    def get_by_phone(self, phone_number: str) -> Lead | None:
        """Return a lead by phone number."""

        for lead in self.leads.values():
            if lead.phone_number == phone_number:
                return lead
        return None

    def upsert(self, lead: Lead) -> Lead:
        """Store or replace a lead."""

        self.leads[lead.lead_id] = lead
        return lead


@dataclass
class InMemoryBookingRepository:
    """In-memory booking store."""

    bookings: dict[str, BookingConfirmation]

    def list(self) -> list[BookingConfirmation]:
        """Return all bookings sorted by schedule time."""

        return sorted(self.bookings.values(), key=lambda item: item.scheduled_for, reverse=True)

    def list_by_lead(self, lead_id: str) -> builtins.list[BookingConfirmation]:
        """Return bookings for a lead."""

        return [booking for booking in self.list() if booking.lead_id == lead_id]

    def create(self, booking: BookingConfirmation) -> BookingConfirmation:
        """Store a booking."""

        self.bookings[booking.booking_id] = booking
        return booking


@dataclass
class InMemoryFAQRepository:
    """In-memory FAQ store with simple keyword search."""

    answers: dict[str, FAQAnswer]

    def search(self, question: str) -> FAQAnswer | None:
        """Return the best FAQ match using token overlap."""

        tokens = {part.lower() for part in question.split() if len(part) > 2}
        best_score = 0
        best_match: FAQAnswer | None = None
        for stored_question, answer in self.answers.items():
            stored_tokens = {part.lower() for part in stored_question.split() if len(part) > 2}
            score = len(tokens & stored_tokens)
            if score > best_score:
                best_score = score
                best_match = answer
        return best_match

    def upsert(self, answer: FAQAnswer) -> FAQAnswer:
        """Store an FAQ answer by question text."""

        self.answers[answer.question] = answer
        return answer


@dataclass
class InMemoryMembershipPlanRepository:
    """In-memory membership plan store."""

    plans: dict[str, MembershipPlan]

    def list(self, branch_id: str | None = None) -> list[MembershipPlan]:
        """Return active plans, optionally filtered by branch."""

        values = [plan for plan in self.plans.values() if plan.is_active]
        if branch_id is not None:
            values = [plan for plan in values if plan.branch_id == branch_id]
        return sorted(values, key=lambda item: item.price_paise)


@dataclass
class InMemoryScheduleRepository:
    """In-memory class schedule store."""

    slots: dict[str, ClassSlot]

    def list(self, branch_id: str | None = None) -> list[ClassSlot]:
        """Return all slots, optionally filtered by branch."""

        values = list(self.slots.values())
        if branch_id is not None:
            values = [slot for slot in values if slot.branch_id == branch_id]
        return sorted(values, key=lambda item: item.start_at)

    def get(self, slot_id: str) -> ClassSlot | None:
        """Return a slot by ID."""

        return self.slots.get(slot_id)

    def update(self, slot: ClassSlot) -> ClassSlot:
        """Store an updated slot."""

        self.slots[slot.slot_id] = slot
        return slot


@dataclass
class InMemoryConversationRepository:
    """In-memory conversation summary store."""

    summaries: dict[str, ConversationSummary]

    def list(self) -> list[ConversationSummary]:
        """Return all summaries sorted by message time."""

        return sorted(self.summaries.values(), key=lambda item: item.last_message_at, reverse=True)

    def list_by_lead(self, lead_id: str) -> builtins.list[ConversationSummary]:
        """Return summaries for a lead."""

        return [summary for summary in self.list() if summary.lead_id == lead_id]

    def create(self, summary: ConversationSummary) -> ConversationSummary:
        """Store a conversation summary."""

        self.summaries[summary.summary_id] = summary
        return summary


@dataclass
class InMemoryStaffTaskRepository:
    """In-memory staff task store."""

    tasks: dict[str, StaffTask]

    def list(self) -> list[StaffTask]:
        """Return staff tasks."""

        return sorted(self.tasks.values(), key=lambda item: item.due_at)

    def create(self, task: StaffTask) -> StaffTask:
        """Store a task."""

        self.tasks[task.task_id] = task
        return task


@dataclass
class InMemoryMessageQueueRepository:
    """In-memory outbound message queue."""

    decisions: dict[str, PolicyDecision]

    def create(self, decision: PolicyDecision) -> PolicyDecision:
        """Store a queued policy decision."""

        if decision.queued_message_id is None:
            raise ValueError("Queued policy decision must include a queued_message_id.")
        self.decisions[decision.queued_message_id] = decision
        return decision

    def list(self) -> list[PolicyDecision]:
        """Return queued outbound messages."""

        return sorted(self.decisions.values(), key=lambda item: item.evaluated_at, reverse=True)


@dataclass
class InMemoryMetricsRepository:
    """In-memory metrics store."""

    daily_snapshots: dict[str, DailyMetrics]
    weekly_digests: dict[str, WeeklyDigest]

    def list_daily(self) -> list[DailyMetrics]:
        """Return daily metrics snapshots."""

        return sorted(self.daily_snapshots.values(), key=lambda item: item.date, reverse=True)

    def write_daily(self, metrics: DailyMetrics) -> DailyMetrics:
        """Store a daily metrics snapshot."""

        self.daily_snapshots[metrics.snapshot_id] = metrics
        return metrics

    def list_weekly(self) -> list[WeeklyDigest]:
        """Return weekly digests."""

        return sorted(self.weekly_digests.values(), key=lambda item: item.week_end, reverse=True)

    def write_weekly(self, digest: WeeklyDigest) -> WeeklyDigest:
        """Store a weekly digest."""

        self.weekly_digests[digest.digest_id] = digest
        return digest


@dataclass
class InMemoryOfferRepository:
    """In-memory offer store."""

    offers: dict[str, Offer]

    def list(self) -> list[Offer]:
        """Return all offers."""

        return sorted(self.offers.values(), key=lambda item: item.title)

    def upsert(self, offer: Offer) -> Offer:
        """Store an offer."""

        self.offers[offer.offer_id] = offer
        return offer


@dataclass
class RepositoryBundle:
    """Aggregated repositories used by service-layer code."""

    business_profiles: BusinessProfileRepository
    leads: LeadRepository
    bookings: BookingRepository
    faqs: FAQRepository
    plans: MembershipPlanRepository
    schedule: ScheduleRepository
    conversations: ConversationRepository
    tasks: StaffTaskRepository
    messages: MessageQueueRepository
    metrics: MetricsRepository
    offers: OfferRepository


def build_seed_repositories(now: datetime | None = None) -> RepositoryBundle:
    """Return a repository bundle with deterministic demo data."""

    current_time = now or datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
    profile = EXAMPLE_PROFILE
    lead_one = EXAMPLE_LEAD
    lead_two = lead_one.model_copy(
        update={
            "lead_id": "lead_002",
            "full_name": "Rahul Verma",
            "phone_number": "+919999000222",
            "stage": LeadStage.NEW,
            "created_at": current_time - timedelta(days=1),
            "last_inbound_at": current_time - timedelta(hours=26),
            "last_outbound_at": None,
            "notes": ["Asked about general fitness and price."],
            "tags": ["new"],
        }
    )
    lead_three = lead_one.model_copy(
        update={
            "lead_id": "lead_003",
            "full_name": "Asha Nair",
            "phone_number": "+919999000333",
            "stage": LeadStage.FOLLOW_UP_DUE,
            "created_at": current_time - timedelta(days=5),
            "last_inbound_at": current_time - timedelta(days=3),
            "last_outbound_at": current_time - timedelta(days=2),
            "whatsapp_opt_in": False,
            "notes": ["Needs manual callback about rehab-safe classes."],
            "tags": ["manual-review"],
        }
    )
    slot_two = EXAMPLE_SLOT.model_copy(
        update={
            "slot_id": "slot_002",
            "class_name": "Cardio Burn",
            "trainer_name": "Coach Mira",
            "start_at": current_time + timedelta(days=1, hours=11),
            "end_at": current_time + timedelta(days=1, hours=12),
            "booked_count": 6,
        }
    )
    slot_three = EXAMPLE_SLOT.model_copy(
        update={
            "slot_id": "slot_003",
            "start_at": current_time + timedelta(days=2, hours=9),
            "end_at": current_time + timedelta(days=2, hours=10),
            "booked_count": 11,
        }
    )
    summary_two = EXAMPLE_SUMMARY.model_copy(
        update={
            "summary_id": "summary_002",
            "lead_id": "lead_002",
            "summary": "Asked for monthly fees and nearby parking.",
            "last_message_at": current_time - timedelta(hours=26),
        }
    )
    daily_two = EXAMPLE_DAILY_METRICS.model_copy(
        update={
            "snapshot_id": "daily_002",
            "date": date(2026, 3, 31),
            "new_leads": 9,
            "qualified_leads": 5,
            "trials_booked": 3,
            "no_shows": 0,
            "joins": 1,
            "lost_leads": 2,
        }
    )
    weekly_digest = EXAMPLE_WEEKLY_DIGEST
    booking_one = EXAMPLE_BOOKING_CONFIRMATION
    task = StaffTask(
        task_id="task_seed_001",
        branch_id="branch_delhi",
        lead_id="lead_003",
        title="Review rehab inquiry manually",
        due_at=current_time + timedelta(hours=4),
        note="This question is outside approved FAQ coverage.",
        status=TaskStatus.OPEN,
    )
    return RepositoryBundle(
        business_profiles=InMemoryBusinessProfileRepository({profile.branch_id: profile}),
        leads=InMemoryLeadRepository(
            {
                lead_one.lead_id: lead_one,
                lead_two.lead_id: lead_two,
                lead_three.lead_id: lead_three,
            }
        ),
        bookings=InMemoryBookingRepository({booking_one.booking_id: booking_one}),
        faqs=InMemoryFAQRepository(
            {
                EXAMPLE_FAQ.question: EXAMPLE_FAQ,
                "Do you have personal training?": FAQAnswer(
                    question="Do you have personal training?",
                    answer="Yes, personal training is available as an add-on after assessment.",
                    source="approved_faq",
                    approved=True,
                ),
                "What time do you open?": FAQAnswer(
                    question="What time do you open?",
                    answer="The branch opens at 6 AM on weekdays and 7 AM on weekends.",
                    source="approved_faq",
                    approved=True,
                ),
            }
        ),
        plans=InMemoryMembershipPlanRepository(
            {
                EXAMPLE_PLAN.plan_id: EXAMPLE_PLAN,
                "plan_002": EXAMPLE_PLAN.model_copy(
                    update={
                        "plan_id": "plan_002",
                        "name": "Quarterly Commit",
                        "price_paise": 649900,
                        "duration_days": 90,
                    }
                ),
            }
        ),
        schedule=InMemoryScheduleRepository(
            {
                EXAMPLE_SLOT.slot_id: EXAMPLE_SLOT,
                slot_two.slot_id: slot_two,
                slot_three.slot_id: slot_three,
            }
        ),
        conversations=InMemoryConversationRepository(
            {
                EXAMPLE_SUMMARY.summary_id: EXAMPLE_SUMMARY,
                summary_two.summary_id: summary_two,
            }
        ),
        tasks=InMemoryStaffTaskRepository({task.task_id: task}),
        messages=InMemoryMessageQueueRepository({}),
        metrics=InMemoryMetricsRepository(
            {
                EXAMPLE_DAILY_METRICS.snapshot_id: EXAMPLE_DAILY_METRICS,
                daily_two.snapshot_id: daily_two,
            },
            {weekly_digest.digest_id: weekly_digest},
        ),
        offers=InMemoryOfferRepository({EXAMPLE_OFFER.offer_id: EXAMPLE_OFFER}),
    )
