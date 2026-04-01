"""Orchestrator service and deterministic fallback model client."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import uuid4

from gym_common import PolicyViolationError, evaluate_whatsapp_policy
from gym_schemas import (
    AlertSeverity,
    BookingFlowResult,
    BookingOutcome,
    BudgetFit,
    BusinessProfile,
    ClassSlot,
    EscalationOutcome,
    FAQAnswer,
    FAQAnswerOutcome,
    FollowupOutcome,
    FollowupPlan,
    Goal,
    HumanEscalation,
    InboundEvent,
    LeadHistory,
    LeadStage,
    LocationFit,
    NextBestAction,
    OrchestratorOutcome,
    PolicyDecision,
    PolicyDeliveryMode,
    QualificationOutcome,
    QualificationResult,
    TimingFit,
    Urgency,
)

from gym_orchestrator.gateway import GymOpsGateway
from gym_orchestrator.intent import IntentName, determine_intent


@dataclass(frozen=True)
class OrchestrationContext:
    """Context prepared for the model client."""

    intent: IntentName
    event: InboundEvent
    history: LeadHistory | None
    business_profile: BusinessProfile
    faq_answer: FAQAnswer | None
    available_slots: list[ClassSlot]
    policy_decision: PolicyDecision | None
    now: datetime


class ModelClient(Protocol):
    """Model client contract."""

    def generate_outcome(self, context: OrchestrationContext) -> OrchestratorOutcome:
        """Generate a typed orchestrator outcome."""


def _infer_goal(message: str) -> Goal:
    """Infer a coarse lead goal from message text."""

    lower_message = message.lower()
    if "weight" in lower_message or "fat" in lower_message:
        return Goal.WEIGHT_LOSS
    if "muscle" in lower_message or "bulk" in lower_message:
        return Goal.MUSCLE_GAIN
    if "rehab" in lower_message or "injury" in lower_message:
        return Goal.REHAB
    if "fitness" in lower_message or "gym" in lower_message:
        return Goal.GENERAL_FITNESS
    return Goal.UNKNOWN


def _infer_timing(message: str) -> TimingFit:
    """Infer preferred workout timing from message text."""

    lower_message = message.lower()
    if "morning" in lower_message:
        return TimingFit.MORNING
    if "afternoon" in lower_message:
        return TimingFit.AFTERNOON
    if "evening" in lower_message or "after office" in lower_message:
        return TimingFit.EVENING
    if "any time" in lower_message or "flexible" in lower_message:
        return TimingFit.FLEXIBLE
    return TimingFit.UNKNOWN


def _build_escalation(event: InboundEvent, reason: str, summary: str) -> HumanEscalation:
    """Create a typed escalation."""

    return HumanEscalation(
        escalation_id=f"esc_{uuid4().hex[:10]}",
        lead_id=event.lead_id,
        reason=reason,
        summary=summary,
        priority=AlertSeverity.MEDIUM,
        created_at=datetime.now(UTC),
    )


@dataclass
class DeterministicModelClient:
    """Fallback deterministic model client used without OpenAI credentials."""

    def generate_outcome(self, context: OrchestrationContext) -> OrchestratorOutcome:
        """Generate a deterministic outcome from preloaded context."""

        if context.intent == "faq":
            if context.faq_answer is None:
                return EscalationOutcome(
                    kind="human_escalation",
                    escalation=_build_escalation(
                        context.event,
                        "Missing approved FAQ answer.",
                        "FAQ answer was not available in the approved knowledge base.",
                    ),
                )
            return FAQAnswerOutcome(kind="faq_answer", answer=context.faq_answer)

        if context.intent == "qualification":
            urgency = (
                Urgency.HIGH
                if "today" in context.event.message_text.lower()
                else Urgency.MEDIUM
            )
            qualification = QualificationResult(
                lead_id=context.event.lead_id,
                goal=_infer_goal(context.event.message_text),
                urgency=urgency,
                timing_fit=_infer_timing(context.event.message_text),
                budget_fit=BudgetFit.UNCLEAR,
                location_fit=LocationFit.UNCLEAR,
                intent_score=78,
                next_best_action=NextBestAction.OFFER_TRIAL_SLOTS,
                missing_fields=[],
                summary="Lead shows intent and should be moved toward a trial offer.",
            )
            return QualificationOutcome(kind="qualification", qualification=qualification)

        if context.intent == "booking":
            if not context.available_slots:
                return EscalationOutcome(
                    kind="human_escalation",
                    escalation=_build_escalation(
                        context.event,
                        "No trial slots available.",
                        "Booking intent detected but there were no open trial slots.",
                    ),
                )
            return BookingOutcome(
                kind="booking_flow",
                booking=BookingFlowResult(
                    lead_id=context.event.lead_id or "unknown_lead",
                    offered_slots=context.available_slots[:3],
                    booking_confirmation=None,
                    message=(
                        "Offer these three trial options and confirm "
                        "the lead's preferred time."
                    ),
                ),
            )

        if context.intent == "followup":
            if context.policy_decision is None or not context.policy_decision.allowed:
                return EscalationOutcome(
                    kind="human_escalation",
                    escalation=_build_escalation(
                        context.event,
                        "Follow-up blocked by policy.",
                        (
                            context.policy_decision.reason
                            if context.policy_decision
                            else "Policy evaluation failed."
                        ),
                    ),
                )
            followup = FollowupPlan(
                lead_id=context.event.lead_id or "unknown_lead",
                stage=(
                    context.history.lead.stage
                    if context.history is not None
                    else LeadStage.FOLLOW_UP_DUE
                ),
                next_contact_at=context.now + timedelta(hours=12),
                delivery_mode=context.policy_decision.delivery_mode,
                cadence_hours=12,
                reason=context.policy_decision.reason,
                message_body=(
                    "Checking in on the trial options we shared."
                    if context.policy_decision.delivery_mode is PolicyDeliveryMode.FREEFORM
                    else None
                ),
                template_name=context.policy_decision.template_name,
            )
            return FollowupOutcome(kind="followup_plan", followup=followup)

        return EscalationOutcome(
            kind="human_escalation",
            escalation=_build_escalation(
                context.event,
                "Manual review required.",
                "The message needs a human because it falls outside v1 guardrails.",
            ),
        )


@dataclass
class OrchestratorService:
    """Inbound event processor for Gym Growth System."""

    gateway: GymOpsGateway
    model_client: ModelClient

    def _build_context(
        self,
        event: InboundEvent,
        history: LeadHistory | None,
    ) -> OrchestrationContext:
        """Load additional context required by the model client."""

        now = datetime.now(UTC)
        intent = determine_intent(event, history)
        business_profile = self.gateway.get_business_profile(event.branch_id)
        faq_answer = self.gateway.get_faq_answer(event.message_text) if intent == "faq" else None
        available_slots = (
            self.gateway.find_available_trial_slots(event.branch_id)
            if intent == "booking"
            else []
        )
        policy_decision = None
        if intent == "followup" and history is not None:
            template_name = (
                "followup_nudge"
                if "followup_nudge" in business_profile.approved_templates
                else None
            )
            policy_decision = evaluate_whatsapp_policy(
                history.lead,
                business_profile,
                now=now,
                template_name=template_name,
            )
        return OrchestrationContext(
            intent=intent,
            event=event,
            history=history,
            business_profile=business_profile,
            faq_answer=faq_answer,
            available_slots=available_slots,
            policy_decision=policy_decision,
            now=now,
        )

    def process_event(self, event: InboundEvent) -> OrchestratorOutcome:
        """Process an inbound event and return a typed outcome."""

        history = self.gateway.search_lead_history(event.phone_number, event.lead_id)
        context = self._build_context(event, history)
        try:
            return self.model_client.generate_outcome(context)
        except PolicyViolationError as error:
            return EscalationOutcome(
                kind="human_escalation",
                escalation=_build_escalation(event, "Policy violation", str(error)),
            )
        except Exception as error:  # pragma: no cover - kept as a final safety net
            return EscalationOutcome(
                kind="human_escalation",
                escalation=_build_escalation(event, "Unhandled error", str(error)),
            )
