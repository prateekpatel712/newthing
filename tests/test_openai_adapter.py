"""OpenAI adapter tests with mocked Responses API calls."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, cast

import pytest
from gym_orchestrator.config import OrchestratorSettings
from gym_orchestrator.openai_adapter import MCP_TOOLSETS, OpenAIResponsesAdapter
from gym_orchestrator.service import OrchestrationContext
from gym_schemas import (
    EXAMPLE_INBOUND_EVENT,
    EXAMPLE_PROFILE,
    BudgetFit,
    Goal,
    LocationFit,
    NextBestAction,
    QualificationResult,
    TimingFit,
    Urgency,
)


@dataclass
class FakeParsedResponse:
    """Simple stand-in for SDK parsed responses."""

    output_parsed: Any


class FakeResponses:
    """Capture parse calls for tests."""

    def __init__(self, outputs: list[Any]) -> None:
        """Store queued outputs."""

        self.outputs = outputs
        self.calls: list[dict[str, Any]] = []

    def parse(self, **kwargs: Any) -> FakeParsedResponse:
        """Return queued outputs or raise queued exceptions."""

        self.calls.append(kwargs)
        item = self.outputs.pop(0)
        if isinstance(item, Exception):
            raise item
        return FakeParsedResponse(output_parsed=item)


@dataclass
class FakeClient:
    """Minimal fake OpenAI client."""

    responses: FakeResponses


def build_context(intent: str) -> OrchestrationContext:
    """Create a reusable orchestration context."""

    return OrchestrationContext(
        intent=cast(Any, intent),
        event=EXAMPLE_INBOUND_EVENT,
        history=None,
        business_profile=EXAMPLE_PROFILE,
        faq_answer=None,
        available_slots=[],
        policy_decision=None,
        now=EXAMPLE_INBOUND_EVENT.received_at,
    )


def build_settings() -> OrchestratorSettings:
    """Return adapter settings for tests."""

    return OrchestratorSettings(
        openai_api_key="test-key",
        openai_model="gpt-5-mini",
        gym_ops_server_url="http://localhost:8002/mcp",
        gym_ops_bearer="secret-token",
        orchestrator_ingest_bearer="ingest-secret",
        business_timezone="Asia/Kolkata",
    )


def test_openai_adapter_scopes_tools_and_metadata() -> None:
    """The adapter should send only the approved tools for the active intent."""

    qualification = QualificationResult(
        lead_id="lead_001",
        goal=Goal.WEIGHT_LOSS,
        urgency=Urgency.HIGH,
        timing_fit=TimingFit.EVENING,
        budget_fit=BudgetFit.FIT,
        location_fit=LocationFit.FIT,
        intent_score=90,
        next_best_action=NextBestAction.OFFER_TRIAL_SLOTS,
        missing_fields=[],
        summary="Great lead.",
    )
    fake_responses = FakeResponses([qualification])
    adapter = OpenAIResponsesAdapter(
        build_settings(),
        client=cast(Any, FakeClient(fake_responses)),
    )

    outcome = adapter.generate_outcome(build_context("qualification"))
    assert outcome.kind == "qualification"
    assert fake_responses.calls[0]["metadata"]["intent"] == "qualification"
    assert fake_responses.calls[0]["tools"][0]["allowed_tools"] == MCP_TOOLSETS["qualification"]


def test_openai_adapter_retries_transient_failures() -> None:
    """Transient parse failures should be retried."""

    qualification = QualificationResult(
        lead_id="lead_001",
        goal=Goal.WEIGHT_LOSS,
        urgency=Urgency.HIGH,
        timing_fit=TimingFit.EVENING,
        budget_fit=BudgetFit.FIT,
        location_fit=LocationFit.FIT,
        intent_score=90,
        next_best_action=NextBestAction.OFFER_TRIAL_SLOTS,
        missing_fields=[],
        summary="Great lead.",
    )
    fake_responses = FakeResponses([RuntimeError("temporary"), qualification])
    adapter = OpenAIResponsesAdapter(
        build_settings(),
        client=cast(Any, FakeClient(fake_responses)),
    )

    outcome = adapter.generate_outcome(build_context("qualification"))
    assert outcome.kind == "qualification"
    assert len(fake_responses.calls) == 2


def test_openai_adapter_raises_when_parse_has_no_structured_output() -> None:
    """Missing parsed output should fail loudly."""

    fake_responses = FakeResponses([None])
    adapter = OpenAIResponsesAdapter(
        build_settings(),
        client=cast(Any, FakeClient(fake_responses)),
    )

    with pytest.raises(RuntimeError):
        adapter.generate_outcome(build_context("escalation"))
