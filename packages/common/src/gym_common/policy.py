"""Channel policy rules for outbound messaging."""

from __future__ import annotations

from datetime import datetime, timedelta

from gym_schemas import BusinessProfile, Lead, MessageChannel, PolicyDecision, PolicyDeliveryMode


def evaluate_whatsapp_policy(
    lead: Lead,
    profile: BusinessProfile,
    *,
    now: datetime,
    template_name: str | None = None,
    cadence_hours: int = 6,
) -> PolicyDecision:
    """Evaluate opt-in, service-window, and cadence rules for WhatsApp."""

    if not lead.whatsapp_opt_in:
        return PolicyDecision(
            lead_id=lead.lead_id,
            channel=MessageChannel.WHATSAPP,
            allowed=False,
            delivery_mode=PolicyDeliveryMode.BLOCKED,
            reason="Lead is not opted in for WhatsApp messaging.",
            audit_log="blocked:not_opted_in",
            evaluated_at=now,
        )

    if lead.last_outbound_at is not None and (
        now - lead.last_outbound_at < timedelta(hours=cadence_hours)
    ):
        return PolicyDecision(
            lead_id=lead.lead_id,
            channel=MessageChannel.WHATSAPP,
            allowed=False,
            delivery_mode=PolicyDeliveryMode.BLOCKED,
            reason="Follow-up cadence limit has not elapsed yet.",
            audit_log="blocked:cadence_limit",
            evaluated_at=now,
        )

    inside_window = (
        lead.last_inbound_at is not None
        and now - lead.last_inbound_at <= timedelta(hours=profile.service_window_hours)
    )
    if inside_window and template_name is None:
        return PolicyDecision(
            lead_id=lead.lead_id,
            channel=MessageChannel.WHATSAPP,
            allowed=True,
            delivery_mode=PolicyDeliveryMode.FREEFORM,
            reason="Lead is inside the customer-service window.",
            audit_log="allowed:freeform",
            evaluated_at=now,
        )

    if template_name is not None and template_name in profile.approved_templates:
        return PolicyDecision(
            lead_id=lead.lead_id,
            channel=MessageChannel.WHATSAPP,
            allowed=True,
            delivery_mode=PolicyDeliveryMode.TEMPLATE,
            reason="Approved template can be used for this lead.",
            audit_log="allowed:template",
            evaluated_at=now,
            template_name=template_name,
        )

    return PolicyDecision(
        lead_id=lead.lead_id,
        channel=MessageChannel.WHATSAPP,
        allowed=False,
        delivery_mode=PolicyDeliveryMode.BLOCKED,
        reason="Outside the service window and no approved template was provided.",
        audit_log="blocked:template_required",
        evaluated_at=now,
        template_name=template_name,
    )
