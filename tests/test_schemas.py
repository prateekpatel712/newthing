"""Schema validation tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from gym_schemas import (
    EXAMPLE_BOOKING_REQUEST,
    EXAMPLE_LEAD,
    BookingRequest,
    MembershipPlan,
    export_json_schema,
)
from pydantic import ValidationError


def test_example_lead_is_valid() -> None:
    """Example lead fixtures should validate without modification."""

    assert EXAMPLE_LEAD.lead_id == "lead_001"


def test_strict_validation_rejects_extra_fields() -> None:
    """Strict schemas should reject unknown fields."""

    payload = EXAMPLE_BOOKING_REQUEST.model_dump(mode="python")
    payload["unexpected"] = "value"
    with pytest.raises(ValidationError):
        BookingRequest.model_validate(payload)


def test_missing_required_field_is_rejected() -> None:
    """Required fields should not be optional by accident."""

    payload = EXAMPLE_LEAD.model_dump(mode="python")
    del payload["phone_number"]
    with pytest.raises(ValidationError):
        type(EXAMPLE_LEAD).model_validate(payload)


def test_negative_money_is_rejected() -> None:
    """Money fields should reject negative values."""

    payload = {
        "plan_id": "plan_bad",
        "branch_id": "branch_delhi",
        "name": "Broken Plan",
        "price_paise": -1,
        "joining_fee_paise": 0,
        "duration_days": 30,
        "description": "Invalid",
        "is_active": True,
    }
    with pytest.raises(ValidationError):
        MembershipPlan.model_validate(payload)


def test_schema_export_writes_json_files() -> None:
    """Schema export should write the expected artifacts."""

    written = export_json_schema()
    assert any(path.name == "Lead.json" for path in written)
    lead_path = next(path for path in written if path.name == "Lead.json")
    lead_schema = Path(lead_path).read_text(encoding="utf-8")
    assert "lead_id" in lead_schema
