"""Strict shared schemas for the Gym Growth System."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    """Base model with strict validation for all operational objects."""

    model_config = ConfigDict(extra="forbid", frozen=True, validate_assignment=True)


class LeadStage(StrEnum):
    """Supported lead lifecycle stages."""

    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    TRIAL_OFFERED = "trial_offered"
    TRIAL_BOOKED = "trial_booked"
    TRIAL_COMPLETED = "trial_completed"
    FOLLOW_UP_DUE = "follow_up_due"
    HUMAN_ESCALATION = "human_escalation"
    JOINED = "joined"
    LOST = "lost"


class Goal(StrEnum):
    """Lead fitness goals."""

    WEIGHT_LOSS = "weight_loss"
    MUSCLE_GAIN = "muscle_gain"
    GENERAL_FITNESS = "general_fitness"
    REHAB = "rehab"
    UNKNOWN = "unknown"


class Urgency(StrEnum):
    """Lead urgency bands."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TimingFit(StrEnum):
    """Time preference categories."""

    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    FLEXIBLE = "flexible"
    UNKNOWN = "unknown"


class BudgetFit(StrEnum):
    """Budget alignment status."""

    FIT = "fit"
    UNCLEAR = "unclear"
    MISMATCH = "mismatch"


class LocationFit(StrEnum):
    """Location alignment status."""

    FIT = "fit"
    UNCLEAR = "unclear"
    MISMATCH = "mismatch"


class NextBestAction(StrEnum):
    """Next action for a qualified or partially qualified lead."""

    FAQ_ANSWER = "faq_answer"
    ASK_MISSING_QUESTION = "ask_missing_question"
    OFFER_TRIAL_SLOTS = "offer_trial_slots"
    HUMAN_ESCALATION = "human_escalation"


class MessageChannel(StrEnum):
    """Inbound and outbound channel types."""

    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"


class LeadSource(StrEnum):
    """Lead acquisition source."""

    WHATSAPP = "whatsapp"
    WEBSITE = "website"
    WALK_IN = "walk_in"
    REFERRAL = "referral"


class BookingStatus(StrEnum):
    """Trial booking status."""

    OFFERED = "offered"
    BOOKED = "booked"
    COMPLETED = "completed"
    NO_SHOW = "no_show"
    CANCELLED = "cancelled"


class AlertSeverity(StrEnum):
    """Alert severity levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TaskStatus(StrEnum):
    """Staff task status."""

    OPEN = "open"
    DONE = "done"
    CANCELLED = "cancelled"


class PolicyDeliveryMode(StrEnum):
    """Allowed outbound delivery modes."""

    FREEFORM = "freeform"
    TEMPLATE = "template"
    BLOCKED = "blocked"


class UserRole(StrEnum):
    """Admin API placeholder roles."""

    OWNER = "owner"
    MANAGER = "manager"
    STAFF = "staff"
    READONLY = "readonly"


class Lead(StrictModel):
    """Lead record tracked by the system."""

    lead_id: str
    business_id: str
    branch_id: str
    full_name: str
    phone_number: str = Field(min_length=8, max_length=20)
    source: LeadSource
    stage: LeadStage
    whatsapp_opt_in: bool
    created_at: AwareDatetime
    last_inbound_at: AwareDatetime | None = None
    last_outbound_at: AwareDatetime | None = None
    goal: Goal | None = None
    city: str
    notes: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class QualificationResult(StrictModel):
    """Lead qualification output."""

    lead_id: str | None = None
    goal: Goal
    urgency: Urgency
    timing_fit: TimingFit
    budget_fit: BudgetFit
    location_fit: LocationFit
    intent_score: int = Field(ge=0, le=100)
    next_best_action: NextBestAction
    missing_fields: list[str] = Field(default_factory=list)
    summary: str


class BookingRequest(StrictModel):
    """Request to create a trial booking."""

    lead_id: str
    branch_id: str
    slot_id: str
    channel: MessageChannel
    requested_at: AwareDatetime


class BookingConfirmation(StrictModel):
    """Confirmed booking response."""

    booking_id: str
    lead_id: str
    branch_id: str
    slot_id: str
    status: BookingStatus
    scheduled_for: AwareDatetime
    confirmation_message: str


class FAQAnswer(StrictModel):
    """Approved FAQ response."""

    question: str
    answer: str
    source: str
    approved: bool
    escalated: bool = False


class FollowupPlan(StrictModel):
    """Follow-up plan constrained by policy."""

    lead_id: str
    stage: LeadStage
    next_contact_at: AwareDatetime
    delivery_mode: PolicyDeliveryMode
    cadence_hours: int = Field(ge=1, le=168)
    reason: str
    message_body: str | None = None
    template_name: str | None = None
    stop_reason: str | None = None


class OwnerAlert(StrictModel):
    """Alert for owner or manager review."""

    alert_id: str
    branch_id: str
    alert_type: str
    severity: AlertSeverity
    message: str
    lead_id: str | None = None
    created_at: AwareDatetime


class DailyMetrics(StrictModel):
    """Daily branch summary metrics."""

    snapshot_id: str
    branch_id: str
    date: date
    new_leads: int = Field(ge=0)
    qualified_leads: int = Field(ge=0)
    trials_booked: int = Field(ge=0)
    no_shows: int = Field(ge=0)
    joins: int = Field(ge=0)
    lost_leads: int = Field(ge=0)
    recurring_objections: list[str] = Field(default_factory=list)
    leads_requiring_human_action: list[str] = Field(default_factory=list)
    recommendation: str


class WeeklyDigest(StrictModel):
    """Weekly owner digest."""

    digest_id: str
    branch_id: str
    week_start: date
    week_end: date
    new_leads: int = Field(ge=0)
    qualified_leads: int = Field(ge=0)
    trials_booked: int = Field(ge=0)
    no_shows: int = Field(ge=0)
    joins: int = Field(ge=0)
    lost_leads: int = Field(ge=0)
    top_recurring_objections: list[str] = Field(default_factory=list)
    leads_requiring_human_action: list[str] = Field(default_factory=list)
    recommendation: str


class BusinessProfile(StrictModel):
    """Business profile used for approved business information."""

    business_id: str
    business_name: str
    branch_id: str
    city: str
    timezone: str
    address: str
    support_phone: str
    whatsapp_number: str
    approved_templates: list[str] = Field(default_factory=list)
    service_window_hours: int = Field(default=24, ge=1, le=72)


class MembershipPlan(StrictModel):
    """Membership plan metadata."""

    plan_id: str
    branch_id: str
    name: str
    price_paise: int = Field(ge=0)
    joining_fee_paise: int = Field(ge=0)
    duration_days: int = Field(ge=1)
    description: str
    is_active: bool


class ClassSlot(StrictModel):
    """Bookable class slot."""

    slot_id: str
    branch_id: str
    class_name: str
    trainer_name: str
    start_at: AwareDatetime
    end_at: AwareDatetime
    capacity: int = Field(ge=1)
    booked_count: int = Field(ge=0)
    is_trial_eligible: bool


class InboundEvent(StrictModel):
    """Inbound event from WhatsApp or web form."""

    event_id: str
    channel: MessageChannel
    source: LeadSource
    received_at: AwareDatetime
    customer_name: str
    phone_number: str
    branch_id: str
    message_text: str = Field(min_length=1)
    lead_id: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class HumanEscalation(StrictModel):
    """Escalation that requires human action."""

    escalation_id: str
    lead_id: str | None = None
    reason: str
    summary: str
    priority: AlertSeverity
    created_at: AwareDatetime


class ConversationSummary(StrictModel):
    """Conversation summary stored for the lead."""

    summary_id: str
    lead_id: str
    channel: MessageChannel
    summary: str
    objections: list[str] = Field(default_factory=list)
    last_message_at: AwareDatetime
    source: str


class StaffTask(StrictModel):
    """Internal task for staff follow-up."""

    task_id: str
    branch_id: str
    lead_id: str | None = None
    title: str
    due_at: AwareDatetime
    note: str
    status: TaskStatus


class Offer(StrictModel):
    """Approved offer content for staff use."""

    offer_id: str
    branch_id: str
    title: str
    description: str
    membership_plan_id: str | None = None
    valid_until: date | None = None
    is_active: bool


class PolicyDecision(StrictModel):
    """Result of channel policy evaluation."""

    lead_id: str
    channel: MessageChannel
    allowed: bool
    delivery_mode: PolicyDeliveryMode
    reason: str
    audit_log: str
    evaluated_at: AwareDatetime
    template_name: str | None = None
    queued_message_id: str | None = None


class LeadHistory(StrictModel):
    """Combined lead history used by orchestration."""

    lead: Lead
    conversation_summaries: list[ConversationSummary] = Field(default_factory=list)
    bookings: list[BookingConfirmation] = Field(default_factory=list)


class BookingFlowResult(StrictModel):
    """Booking flow output."""

    lead_id: str
    offered_slots: list[ClassSlot] = Field(default_factory=list)
    booking_confirmation: BookingConfirmation | None = None
    message: str


class FAQAnswerOutcome(StrictModel):
    """Orchestrator output for an FAQ answer."""

    kind: Literal["faq_answer"]
    answer: FAQAnswer


class QualificationOutcome(StrictModel):
    """Orchestrator output for a qualification result."""

    kind: Literal["qualification"]
    qualification: QualificationResult


class BookingOutcome(StrictModel):
    """Orchestrator output for a booking flow."""

    kind: Literal["booking_flow"]
    booking: BookingFlowResult


class FollowupOutcome(StrictModel):
    """Orchestrator output for a follow-up plan."""

    kind: Literal["followup_plan"]
    followup: FollowupPlan


class EscalationOutcome(StrictModel):
    """Orchestrator output for a human escalation."""

    kind: Literal["human_escalation"]
    escalation: HumanEscalation


OrchestratorOutcome = Annotated[
    FAQAnswerOutcome
    | QualificationOutcome
    | BookingOutcome
    | FollowupOutcome
    | EscalationOutcome,
    Field(discriminator="kind"),
]
