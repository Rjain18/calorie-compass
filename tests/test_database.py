"""Unit tests for the SQLite database layer."""

import os
import tempfile
import time

import pytest

from src import database
from src.models import UserProfile


@pytest.fixture
def temp_db_path(monkeypatch: pytest.MonkeyPatch) -> str:
    """Point DATABASE.DB_PATH at a temporary file and clean up after."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setattr(database, "DB_PATH", path)
    yield path
    os.remove(path)


class TestDatabase:
    def test_init_db_creates_table(self, temp_db_path: str) -> None:
        database.init_db()
        profiles = database.get_all_profiles()
        assert profiles == []

    def test_save_and_get_profile(self, temp_db_path: str) -> None:
        database.init_db()
        profile = UserProfile(
            name="Alice", weight=65.0, height=165.0, age=30
        )
        profile.bmi = profile.calculate_bmi()
        pid = database.save_profile(profile)
        assert pid is not None
        assert pid > 0

        profiles = database.get_all_profiles()
        assert len(profiles) == 1
        saved = profiles[0]
        assert saved.id == pid
        assert saved.name == "Alice"
        assert saved.weight == 65.0
        assert saved.height == 165.0
        assert saved.age == 30
        assert saved.bmi == 23.88

    def test_multiple_profiles_ordered_newest_first(self, temp_db_path: str) -> None:
        database.init_db()
        p1 = UserProfile(name="First", weight=60.0, height=160.0, age=25)
        p1.bmi = p1.calculate_bmi()
        database.save_profile(p1)

        # Small delay so created_at timestamps differ
        time.sleep(0.01)

        p2 = UserProfile(name="Second", weight=70.0, height=175.0, age=30)
        p2.bmi = p2.calculate_bmi()
        database.save_profile(p2)

        profiles = database.get_all_profiles()
        assert len(profiles) == 2
        assert profiles[0].name == "Second"
        assert profiles[1].name == "First"

    def test_delete_profile(self, temp_db_path: str) -> None:
        database.init_db()
        profile = UserProfile(name="ToDelete", weight=80.0, height=180.0, age=40)
        profile.bmi = profile.calculate_bmi()
        pid = database.save_profile(profile)

        assert database.delete_profile(pid) is True
        assert len(database.get_all_profiles()) == 0

    def test_delete_nonexistent_profile(self, temp_db_path: str) -> None:
        database.init_db()
        assert database.delete_profile(99999) is False