"""OpenAI Responses API adapter for orchestrator runtime."""

from __future__ import annotations

from typing import Any, cast

from gym_common import retry_sync
from gym_common.logging_utils import get_logger
from gym_schemas import (
    BookingFlowResult,
    BookingOutcome,
    EscalationOutcome,
    FAQAnswer,
    FAQAnswerOutcome,
    FollowupOutcome,
    FollowupPlan,
    HumanEscalation,
    OrchestratorOutcome,
    QualificationOutcome,
    QualificationResult,
)
from openai import OpenAI

from gym_orchestrator.config import OrchestratorSettings
from gym_orchestrator.prompts import (
    BOOKING_PROMPT,
    FAQ_ANSWER_PROMPT,
    FOLLOWUP_PROMPT,
    LEAD_QUALIFICATION_PROMPT,
    MAIN_ORCHESTRATOR_PROMPT,
)
from gym_orchestrator.service import ModelClient, OrchestrationContext

MCP_TOOLSETS: dict[str, list[str]] = {
    "faq": ["get_business_profile", "get_faq_answer", "search_lead_history"],
    "qualification": ["get_business_profile", "search_lead_history"],
    "booking": [
        "search_lead_history",
        "find_available_trial_slots",
        "create_trial_booking",
        "set_lead_stage",
    ],
    "followup": [
        "search_lead_history",
        "queue_whatsapp_reply",
        "queue_whatsapp_template",
        "create_staff_task",
    ],
    "escalation": ["search_lead_history", "create_staff_task"],
}


class OpenAIResponsesAdapter(ModelClient):
    """OpenAI Responses API adapter with scoped MCP tool access."""

    def __init__(
        self,
        settings: OrchestratorSettings,
        *,
        client: OpenAI | None = None,
    ) -> None:
        """Store OpenAI client dependencies."""

        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for OpenAIResponsesAdapter.")
        self.settings = settings
        self.client = client or OpenAI(api_key=settings.openai_api_key)
        self.logger = get_logger("gym_orchestrator.openai")

    def _build_mcp_tool(self, allowed_tools: list[str]) -> dict[str, object]:
        """Build a scoped MCP tool definition for the current turn."""

        return {
            "type": "mcp",
            "server_label": "gym_ops",
            "server_url": self.settings.gym_ops_server_url,
            "authorization": f"Bearer {self.settings.gym_ops_bearer}",
            "allowed_tools": allowed_tools,
            "require_approval": "never",
        }

    def _build_input(self, context: OrchestrationContext) -> str:
        """Build the model input payload."""

        history_payload = (
            context.history.model_dump_json(indent=2) if context.history is not None else "null"
        )
        faq_payload = (
            context.faq_answer.model_dump_json(indent=2)
            if context.faq_answer is not None
            else "null"
        )
        slots_payload = [slot.model_dump(mode="json") for slot in context.available_slots]
        business_profile = context.business_profile.model_dump(mode="json")
        policy_payload = (
            context.policy_decision.model_dump(mode="json")
            if context.policy_decision is not None
            else None
        )
        return (
            "Inbound event:\n"
            f"{context.event.model_dump_json(indent=2)}\n\n"
            "Lead history:\n"
            f"{history_payload}\n\n"
            "Business profile:\n"
            f"{business_profile}\n\n"
            "FAQ answer candidate:\n"
            f"{faq_payload}\n\n"
            "Available trial slots:\n"
            f"{slots_payload}\n\n"
            "Policy decision:\n"
            f"{policy_payload}\n"
        )

    def _parse_structured(
        self,
        *,
        model_cls: type[Any],
        context: OrchestrationContext,
        instructions: str,
        allowed_tools: list[str],
    ) -> Any:
        """Call the Responses API with structured output parsing."""

        def operation() -> Any:
            return self.client.responses.parse(
                model=self.settings.openai_model,
                instructions=f"{MAIN_ORCHESTRATOR_PROMPT}\n\n{instructions}",
                input=self._build_input(context),
                metadata={"event_id": context.event.event_id, "intent": context.intent},
                safety_identifier=context.event.lead_id or context.event.event_id,
                text_format=model_cls,
                tools=[cast(Any, self._build_mcp_tool(allowed_tools))],
                tool_choice="auto",
                temperature=0.1,
                max_output_tokens=800,
            )

        response = retry_sync(
            "openai_responses_parse",
            operation,
            logger=self.logger,
            attempts=3,
        )
        parsed = getattr(response, "output_parsed", None)
        if parsed is None:
            raise RuntimeError("OpenAI response did not include parsed output.")
        return parsed

    def generate_outcome(self, context: OrchestrationContext) -> OrchestratorOutcome:
        """Generate a typed outcome for the inbound event."""

        if context.intent == "faq":
            answer = self._parse_structured(
                model_cls=FAQAnswer,
                context=context,
                instructions=FAQ_ANSWER_PROMPT,
                allowed_tools=MCP_TOOLSETS["faq"],
            )
            return FAQAnswerOutcome(kind="faq_answer", answer=answer)
        if context.intent == "qualification":
            qualification = self._parse_structured(
                model_cls=QualificationResult,
                context=context,
                instructions=LEAD_QUALIFICATION_PROMPT,
                allowed_tools=MCP_TOOLSETS["qualification"],
            )
            return QualificationOutcome(kind="qualification", qualification=qualification)
        if context.intent == "booking":
            booking_flow = self._parse_structured(
                model_cls=BookingFlowResult,
                context=context,
                instructions=BOOKING_PROMPT,
                allowed_tools=MCP_TOOLSETS["booking"],
            )
            return BookingOutcome(kind="booking_flow", booking=booking_flow)
        if context.intent == "followup":
            followup = self._parse_structured(
                model_cls=FollowupPlan,
                context=context,
                instructions=FOLLOWUP_PROMPT,
                allowed_tools=MCP_TOOLSETS["followup"],
            )
            return FollowupOutcome(kind="followup_plan", followup=followup)
        escalation = self._parse_structured(
            model_cls=HumanEscalation,
            context=context,
            instructions="Create a human escalation grounded in the approved facts only.",
            allowed_tools=MCP_TOOLSETS["escalation"],
        )
        return EscalationOutcome(kind="human_escalation", escalation=escalation)
