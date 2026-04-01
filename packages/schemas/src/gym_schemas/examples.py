"""Example schema fixtures used by tests and docs."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from gym_schemas.models import (
    AlertSeverity,
    BookingConfirmation,
    BookingFlowResult,
    BookingRequest,
    BookingStatus,
    BudgetFit,
    BusinessProfile,
    ClassSlot,
    ConversationSummary,
    DailyMetrics,
    FAQAnswer,
    FAQAnswerOutcome,
    FollowupOutcome,
    FollowupPlan,
    Goal,
    HumanEscalation,
    InboundEvent,
    Lead,
    LeadHistory,
    LeadSource,
    LeadStage,
    LocationFit,
    MembershipPlan,
    MessageChannel,
    NextBestAction,
    Offer,
    PolicyDecision,
    PolicyDeliveryMode,
    QualificationOutcome,
    QualificationResult,
    StaffTask,
    TaskStatus,
    TimingFit,
    Urgency,
    WeeklyDigest,
)

NOW = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)

EXAMPLE_LEAD = Lead(
    lead_id="lead_001",
    business_id="biz_demo",
    branch_id="branch_delhi",
    full_name="Priya Sharma",
    phone_number="+919999000111",
    source=LeadSource.WHATSAPP,
    stage=LeadStage.QUALIFIED,
    whatsapp_opt_in=True,
    created_at=NOW - timedelta(days=2),
    last_inbound_at=NOW - timedelta(hours=2),
    last_outbound_at=NOW - timedelta(hours=1),
    goal=Goal.WEIGHT_LOSS,
    city="Delhi",
    notes=["Interested in evening batches."],
    tags=["warm"],
)

EXAMPLE_QUALIFICATION = QualificationResult(
    lead_id="lead_001",
    goal=Goal.WEIGHT_LOSS,
    urgency=Urgency.HIGH,
    timing_fit=TimingFit.EVENING,
    budget_fit=BudgetFit.FIT,
    location_fit=LocationFit.FIT,
    intent_score=86,
    next_best_action=NextBestAction.OFFER_TRIAL_SLOTS,
    missing_fields=[],
    summary="Strong lead for an evening trial this week.",
)

EXAMPLE_SLOT = ClassSlot(
    slot_id="slot_001",
    branch_id="branch_delhi",
    class_name="Strength Starter",
    trainer_name="Coach Arjun",
    start_at=NOW + timedelta(days=1, hours=9),
    end_at=NOW + timedelta(days=1, hours=10),
    capacity=12,
    booked_count=4,
    is_trial_eligible=True,
)

EXAMPLE_BOOKING_REQUEST = BookingRequest(
    lead_id="lead_001",
    branch_id="branch_delhi",
    slot_id="slot_001",
    channel=MessageChannel.WHATSAPP,
    requested_at=NOW,
)

EXAMPLE_BOOKING_CONFIRMATION = BookingConfirmation(
    booking_id="booking_001",
    lead_id="lead_001",
    branch_id="branch_delhi",
    slot_id="slot_001",
    status=BookingStatus.BOOKED,
    scheduled_for=EXAMPLE_SLOT.start_at,
    confirmation_message="Your trial is booked for tomorrow at 6 PM.",
)

EXAMPLE_FAQ = FAQAnswer(
    question="What are your monthly fees?",
    answer="Monthly plans start at Rs 2,499 plus a one-time joining fee.",
    source="approved_faq",
    approved=True,
)

EXAMPLE_FOLLOWUP = FollowupPlan(
    lead_id="lead_001",
    stage=LeadStage.FOLLOW_UP_DUE,
    next_contact_at=NOW + timedelta(hours=12),
    delivery_mode=PolicyDeliveryMode.FREEFORM,
    cadence_hours=12,
    reason="Lead asked for one day to confirm schedule.",
    message_body="Checking in with the evening slot options we shared.",
)

EXAMPLE_ESCALATION = HumanEscalation(
    escalation_id="esc_001",
    lead_id="lead_001",
    reason="Requested a price exception outside policy.",
    summary="Lead wants a custom discount that requires manager review.",
    priority=AlertSeverity.MEDIUM,
    created_at=NOW,
)

EXAMPLE_PROFILE = BusinessProfile(
    business_id="biz_demo",
    business_name="PeakForm Fitness",
    branch_id="branch_delhi",
    city="Delhi",
    timezone="Asia/Kolkata",
    address="12 Connaught Place, New Delhi",
    support_phone="+911140000001",
    whatsapp_number="+919999123456",
    approved_templates=["trial_reminder", "followup_nudge"],
)

EXAMPLE_PLAN = MembershipPlan(
    plan_id="plan_001",
    branch_id="branch_delhi",
    name="Monthly Transformation",
    price_paise=249900,
    joining_fee_paise=99900,
    duration_days=30,
    description="Unlimited gym access and onboarding plan.",
    is_active=True,
)

EXAMPLE_SUMMARY = ConversationSummary(
    summary_id="summary_001",
    lead_id="lead_001",
    channel=MessageChannel.WHATSAPP,
    summary="Asked about fees and evening availability.",
    objections=["price"],
    last_message_at=NOW - timedelta(hours=2),
    source="inbound_whatsapp",
)

EXAMPLE_HISTORY = LeadHistory(
    lead=EXAMPLE_LEAD,
    conversation_summaries=[EXAMPLE_SUMMARY],
    bookings=[EXAMPLE_BOOKING_CONFIRMATION],
)

EXAMPLE_TASK = StaffTask(
    task_id="task_001",
    branch_id="branch_delhi",
    lead_id="lead_001",
    title="Call lead about custom nutrition question",
    due_at=NOW + timedelta(hours=6),
    note="Escalated because FAQ coverage is missing.",
    status=TaskStatus.OPEN,
)

EXAMPLE_OFFER = Offer(
    offer_id="offer_001",
    branch_id="branch_delhi",
    title="Summer Trial Pass",
    description="One free assessment with any 3-month sign-up.",
    membership_plan_id="plan_001",
    valid_until=date(2026, 4, 30),
    is_active=True,
)

EXAMPLE_POLICY = PolicyDecision(
    lead_id="lead_001",
    channel=MessageChannel.WHATSAPP,
    allowed=True,
    delivery_mode=PolicyDeliveryMode.FREEFORM,
    reason="Lead is opted in and inside the customer-service window.",
    audit_log="freeform allowed",
    evaluated_at=NOW,
)

EXAMPLE_DAILY_METRICS = DailyMetrics(
    snapshot_id="daily_001",
    branch_id="branch_delhi",
    date=date(2026, 4, 1),
    new_leads=11,
    qualified_leads=6,
    trials_booked=4,
    no_shows=1,
    joins=2,
    lost_leads=1,
    recurring_objections=["price", "distance"],
    leads_requiring_human_action=["lead_001"],
    recommendation="Focus evening trial follow-ups within four hours.",
)

EXAMPLE_WEEKLY_DIGEST = WeeklyDigest(
    digest_id="weekly_001",
    branch_id="branch_delhi",
    week_start=date(2026, 3, 25),
    week_end=date(2026, 3, 31),
    new_leads=48,
    qualified_leads=27,
    trials_booked=15,
    no_shows=3,
    joins=8,
    lost_leads=5,
    top_recurring_objections=["price", "timing"],
    leads_requiring_human_action=["lead_001", "lead_002"],
    recommendation="Add one more beginner evening slot on weekdays.",
)

EXAMPLE_INBOUND_EVENT = InboundEvent(
    event_id="event_001",
    channel=MessageChannel.WHATSAPP,
    source=LeadSource.WHATSAPP,
    received_at=NOW,
    customer_name="Priya Sharma",
    phone_number="+919999000111",
    branch_id="branch_delhi",
    message_text="What are your evening trial timings?",
    lead_id="lead_001",
    metadata={"campaign": "meta_ads"},
)

EXAMPLE_BOOKING_FLOW = BookingFlowResult(
    lead_id="lead_001",
    offered_slots=[EXAMPLE_SLOT],
    booking_confirmation=EXAMPLE_BOOKING_CONFIRMATION,
    message="Booked the first available evening trial slot.",
)

EXAMPLE_OUTCOMES = {
    "faq_answer": FAQAnswerOutcome(kind="faq_answer", answer=EXAMPLE_FAQ),
    "qualification": QualificationOutcome(
        kind="qualification",
        qualification=EXAMPLE_QUALIFICATION,
    ),
    "followup_plan": FollowupOutcome(kind="followup_plan", followup=EXAMPLE_FOLLOWUP),
}
