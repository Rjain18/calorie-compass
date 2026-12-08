"""Unit tests for the weight logger."""

import os
import tempfile

import pytest

from src import database
from src.models import UserProfile
from src import weight_logger


@pytest.fixture
def temp_db(monkeypatch: pytest.MonkeyPatch) -> str:
    """Point the DB at a temp file, init it, and create one profile."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setattr(database, "DB_PATH", path)
    database.init_db()
    profile = UserProfile(name="Alice", weight=65.0, height=165.0, age=30)
    profile.bmi = profile.calculate_bmi()
    database.save_profile(profile)
    yield path
    os.remove(path)


class TestWeightLogger:
    def test_log_and_retrieve_weight(self, temp_db: str) -> None:
        profile = database.get_all_profiles()[0]
        log_id = weight_logger.log_daily_weight(profile.id, 70.0, "2024-01-10")
        assert log_id is not None
        assert log_id > 0

        logs = weight_logger.get_profile_weight_history(profile.id)
        assert len(logs) == 1
        assert logs[0].weight == 70.0
        assert logs[0].date == "2024-01-10"
        assert logs[0].profile_id == profile.id

    def test_prevents_duplicate_same_day(self, temp_db: str) -> None:
        profile = database.get_all_profiles()[0]
        weight_logger.log_daily_weight(profile.id, 70.0, "2024-01-10")
        with pytest.raises(ValueError, match="already exists"):
            weight_logger.log_daily_weight(profile.id, 71.0, "2024-01-10")

    def test_invalid_weight_raises(self, temp_db: str) -> None:
        profile = database.get_all_profiles()[0]
        with pytest.raises(ValueError):
            weight_logger.log_daily_weight(profile.id, -5.0, "2024-01-10")

    def test_invalid_date_format_raises(self, temp_db: str) -> None:
        profile = database.get_all_profiles()[0]
        with pytest.raises(ValueError, match="YYYY-MM-DD"):
            weight_logger.log_daily_weight(profile.id, 70.0, "not-a-date")

    def test_multiple_logs_ordered_oldest_first(self, temp_db: str) -> None:
        profile = database.get_all_profiles()[0]
        weight_logger.log_daily_weight(profile.id, 70.0, "2024-01-10")
        weight_logger.log_daily_weight(profile.id, 69.0, "2024-01-08")
        weight_logger.log_daily_weight(profile.id, 71.0, "2024-01-12")

        logs = weight_logger.get_profile_weight_history(profile.id)
        assert len(logs) == 3
        assert [log.date for log in logs] == ["2024-01-08", "2024-01-10", "2024-01-12"]
        assert [log.weight for log in logs] == [69.0, 70.0, 71.0]

    def test_delete_weight_log(self, temp_db: str) -> None:
        profile = database.get_all_profiles()[0]
        log_id = weight_logger.log_daily_weight(profile.id, 70.0, "2024-01-10")
        assert weight_logger.remove_weight_log(log_id) is True
        assert len(weight_logger.get_profile_weight_history(profile.id)) == 0

    def test_get_most_recent_weight(self, temp_db: str) -> None:
        profile = database.get_all_profiles()[0]
        assert weight_logger.get_most_recent_weight(profile.id) is None

        weight_logger.log_daily_weight(profile.id, 70.0, "2024-01-10")
        weight_logger.log_daily_weight(profile.id, 71.0, "2024-01-12")

        latest = weight_logger.get_most_recent_weight(profile.id)
        assert latest is not None
        assert latest.date == "2024-01-12"
        assert latest.weight == 71.0

    def test_log_weight_defaults_to_today(self, temp_db: str) -> None:
        from datetime import date

        profile = database.get_all_profiles()[0]
        log_id = weight_logger.log_daily_weight(profile.id, 70.0)
        assert log_id is not None
        logs = weight_logger.get_profile_weight_history(profile.id)
        assert len(logs) == 1
        assert logs[0].date == date.today().isoformat()
