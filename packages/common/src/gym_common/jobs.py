"""Reporting jobs and scheduler hooks."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from gym_schemas import (
    AlertSeverity,
    DailyMetrics,
    LeadStage,
    OwnerAlert,
    StaffTask,
    WeeklyDigest,
)

from gym_common.service_layer import GymOpsService


def stale_lead_reminders(service: GymOpsService, *, now: datetime) -> list[StaffTask]:
    """Create reminder tasks for stale but active leads."""

    reminders = []
    for lead in service.list_leads():
        if lead.stage in {LeadStage.JOINED, LeadStage.LOST}:
            continue
        if lead.last_inbound_at is None or now - lead.last_inbound_at > timedelta(days=2):
            reminders.append(
                service.create_staff_task(
                    branch_id=lead.branch_id,
                    lead_id=lead.lead_id,
                    title=f"Follow up with {lead.full_name}",
                    due_at=now + timedelta(hours=2),
                    note="Lead is stale and needs human attention.",
                )
            )
    return reminders


def daily_owner_digest(service: GymOpsService, *, branch_id: str, on_date: date) -> DailyMetrics:
    """Generate and store a daily metrics summary."""

    leads = [lead for lead in service.list_leads() if lead.branch_id == branch_id]
    bookings = [booking for booking in service.list_bookings() if booking.branch_id == branch_id]
    metrics = DailyMetrics(
        snapshot_id=f"daily_{on_date.isoformat()}",
        branch_id=branch_id,
        date=on_date,
        new_leads=sum(1 for lead in leads if lead.created_at.date() == on_date),
        qualified_leads=sum(
            1
            for lead in leads
            if lead.stage in {LeadStage.QUALIFIED, LeadStage.TRIAL_BOOKED}
        ),
        trials_booked=sum(1 for booking in bookings if booking.scheduled_for.date() == on_date),
        no_shows=sum(1 for booking in bookings if booking.status.value == "no_show"),
        joins=sum(1 for lead in leads if lead.stage is LeadStage.JOINED),
        lost_leads=sum(1 for lead in leads if lead.stage is LeadStage.LOST),
        recurring_objections=["price", "timing"],
        leads_requiring_human_action=[lead.lead_id for lead in leads if not lead.whatsapp_opt_in],
        recommendation="Focus on same-day trial confirmations for warm evening leads.",
    )
    return service.write_daily_metrics(metrics)


def weekly_funnel_summary(
    service: GymOpsService,
    *,
    branch_id: str,
    week_start: date,
    week_end: date,
) -> WeeklyDigest:
    """Generate and store a weekly funnel summary."""

    leads = [lead for lead in service.list_leads() if lead.branch_id == branch_id]
    bookings = [booking for booking in service.list_bookings() if booking.branch_id == branch_id]
    digest = WeeklyDigest(
        digest_id=f"weekly_{week_start.isoformat()}",
        branch_id=branch_id,
        week_start=week_start,
        week_end=week_end,
        new_leads=sum(1 for lead in leads if week_start <= lead.created_at.date() <= week_end),
        qualified_leads=sum(
            1
            for lead in leads
            if lead.stage in {LeadStage.QUALIFIED, LeadStage.TRIAL_BOOKED}
        ),
        trials_booked=sum(
            1 for booking in bookings if week_start <= booking.scheduled_for.date() <= week_end
        ),
        no_shows=sum(1 for booking in bookings if booking.status.value == "no_show"),
        joins=sum(1 for lead in leads if lead.stage is LeadStage.JOINED),
        lost_leads=sum(1 for lead in leads if lead.stage is LeadStage.LOST),
        top_recurring_objections=["price", "distance"],
        leads_requiring_human_action=[
            lead.lead_id
            for lead in leads
            if lead.stage is LeadStage.HUMAN_ESCALATION
        ],
        recommendation="Add one manager callback block for rehab and pricing exceptions.",
    )
    return service.write_weekly_digest(digest)


def no_show_report(service: GymOpsService, *, branch_id: str, on_date: date) -> list[OwnerAlert]:
    """Produce alerts for no-show bookings on a given day."""

    alerts: list[OwnerAlert] = []
    for booking in service.list_bookings():
        if booking.branch_id != branch_id or booking.scheduled_for.date() != on_date:
            continue
        if booking.status.value == "no_show":
            alerts.append(
                OwnerAlert(
                    alert_id=f"alert_{booking.booking_id}",
                    branch_id=branch_id,
                    alert_type="no_show",
                    severity=AlertSeverity.MEDIUM,
                    message=f"Lead {booking.lead_id} missed the scheduled trial.",
                    lead_id=booking.lead_id,
                    created_at=datetime.now(UTC),
                )
            )
    return alerts


def run_scheduler_hooks(service: GymOpsService, *, now: datetime) -> dict[str, object]:
    """Run the lightweight reporting jobs."""

    return {
        "stale_lead_reminders": stale_lead_reminders(service, now=now),
        "daily_owner_digest": daily_owner_digest(
            service,
            branch_id="branch_delhi",
            on_date=now.date(),
        ),
        "weekly_funnel_summary": weekly_funnel_summary(
            service,
            branch_id="branch_delhi",
            week_start=now.date() - timedelta(days=6),
            week_end=now.date(),
        ),
        "no_show_report": no_show_report(service, branch_id="branch_delhi", on_date=now.date()),
    }
