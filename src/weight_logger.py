"""Business logic for daily weight logging."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from .database import (
    delete_weight_log,
    get_all_profiles,
    get_weight_logs,
    get_latest_weight,
    log_weight,
)
from .models import WeightLog


def log_daily_weight(
    profile_id: int, weight: float, log_date: Optional[str] = None
) -> int:
    """Log a weight for a profile on a given date.

    Prevents duplicate same-day entries. Returns the new log's row ID.
    Raises ValueError if the weight is invalid or an entry already exists
    for the given date.
    """
    if log_date is None:
        log_date = date.today().isoformat()

    # Validate the date format (YYYY-MM-DD).
    try:
        datetime.strptime(log_date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Date must be in YYYY-MM-DD format.") from exc

    # Validate weight range.
    if weight <= 0 or weight > 500:
        raise ValueError("Weight must be between 0 and 500 kg.")

    # Prevent duplicate same-day entries (friendly check before the DB constraint).
    existing = get_weight_logs(profile_id)
    for log in existing:
        if log.date == log_date:
            raise ValueError(f"A weight entry already exists for {log_date}.")

    return log_weight(profile_id, log_date, weight)


def get_profile_weight_history(profile_id: int) -> list[WeightLog]:
    """Return all weight logs for a profile, oldest first."""
    return get_weight_logs(profile_id)


def remove_weight_log(log_id: int) -> bool:
    """Delete a weight log entry by ID."""
    return delete_weight_log(log_id)


def get_most_recent_weight(profile_id: int) -> Optional[WeightLog]:
    """Return the most recent weight log for a profile, or None."""
    return get_latest_weight(profile_id)


def list_profiles() -> list:
    """Return all profiles (for the weight-log profile selector)."""
    return get_all_profiles()
