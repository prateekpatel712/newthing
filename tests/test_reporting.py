"""Reporting job tests."""

from __future__ import annotations

from datetime import datetime, timedelta

from gym_common import GymOpsService
from gym_common.jobs import (
    daily_owner_digest,
    no_show_report,
    run_scheduler_hooks,
    stale_lead_reminders,
    weekly_funnel_summary,
)
from gym_schemas import EXAMPLE_BOOKING_CONFIRMATION, BookingStatus


def test_stale_lead_reminders_create_tasks(
    service: GymOpsService,
    now: datetime,
) -> None:
    """Stale active leads should produce reminder tasks."""

    reminders = stale_lead_reminders(service, now=now)
    assert reminders
    assert all(task.status.value == "open" for task in reminders)


def test_daily_and_weekly_reporting_store_metrics(
    service: GymOpsService,
    now: datetime,
) -> None:
    """Daily and weekly jobs should store typed metric snapshots."""

    daily = daily_owner_digest(service, branch_id="branch_delhi", on_date=now.date())
    weekly = weekly_funnel_summary(
        service,
        branch_id="branch_delhi",
        week_start=now.date() - timedelta(days=6),
        week_end=now.date(),
    )
    assert daily in service.list_daily_metrics()
    assert weekly in service.list_weekly_digests()


def test_no_show_report_returns_alerts(service: GymOpsService, now: datetime) -> None:
    """No-show bookings should appear in the generated report."""

    no_show_booking = EXAMPLE_BOOKING_CONFIRMATION.model_copy(
        update={
            "booking_id": "booking_no_show",
            "status": BookingStatus.NO_SHOW,
            "scheduled_for": now,
        }
    )
    service.repositories.bookings.create(no_show_booking)
    alerts = no_show_report(service, branch_id="branch_delhi", on_date=now.date())
    assert alerts
    assert alerts[0].alert_type == "no_show"


def test_scheduler_hooks_run(service: GymOpsService, now: datetime) -> None:
    """Scheduler hooks should return all expected job outputs."""

    result = run_scheduler_hooks(service, now=now)
    expected_keys = {
        "stale_lead_reminders",
        "daily_owner_digest",
        "weekly_funnel_summary",
        "no_show_report",
    }
    assert expected_keys <= set(result)
