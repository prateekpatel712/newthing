"""JSON schema export entry point for shared models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from gym_schemas.models import (
    BookingConfirmation,
    BookingFlowResult,
    BookingRequest,
    BusinessProfile,
    ClassSlot,
    ConversationSummary,
    DailyMetrics,
    FAQAnswer,
    FollowupPlan,
    HumanEscalation,
    InboundEvent,
    Lead,
    LeadHistory,
    MembershipPlan,
    Offer,
    PolicyDecision,
    QualificationResult,
    StaffTask,
    WeeklyDigest,
)

SCHEMA_MODELS: dict[str, type[Any]] = {
    "Lead": Lead,
    "QualificationResult": QualificationResult,
    "BookingRequest": BookingRequest,
    "BookingConfirmation": BookingConfirmation,
    "FAQAnswer": FAQAnswer,
    "FollowupPlan": FollowupPlan,
    "DailyMetrics": DailyMetrics,
    "WeeklyDigest": WeeklyDigest,
    "BusinessProfile": BusinessProfile,
    "MembershipPlan": MembershipPlan,
    "ClassSlot": ClassSlot,
    "InboundEvent": InboundEvent,
    "HumanEscalation": HumanEscalation,
    "ConversationSummary": ConversationSummary,
    "StaffTask": StaffTask,
    "Offer": Offer,
    "PolicyDecision": PolicyDecision,
    "LeadHistory": LeadHistory,
    "BookingFlowResult": BookingFlowResult,
}


def export_json_schema() -> list[Path]:
    """Write JSON schema artifacts for shared models."""

    repo_root = Path(__file__).resolve().parents[4]
    output_dir = repo_root / "docs" / "schemas"
    output_dir.mkdir(parents=True, exist_ok=True)

    written_paths: list[Path] = []
    for name, model in SCHEMA_MODELS.items():
        destination = output_dir / f"{name}.json"
        destination.write_text(
            json.dumps(model.model_json_schema(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
        written_paths.append(destination)
    return written_paths


def main() -> None:
    """CLI entry point."""

    for path in export_json_schema():
        print(path)


if __name__ == "__main__":
    main()

