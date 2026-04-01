"""Seed utility entry point."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime

from gym_common.repositories import build_seed_repositories


def main() -> None:
    """Print deterministic seed summary information."""

    command = sys.argv[1] if len(sys.argv) > 1 else "summary"
    repositories = build_seed_repositories(datetime(2026, 4, 1, 9, 0, tzinfo=UTC))
    payload = {
        "command": command,
        "leads": len(repositories.leads.list()),
        "bookings": len(repositories.bookings.list()),
        "plans": len(repositories.plans.list()),
        "schedule_slots": len(repositories.schedule.list()),
    }
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()

