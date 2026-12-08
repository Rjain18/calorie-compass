"""SQLite data storage for user profiles."""

import os
import sqlite3
from typing import List, Optional

from .models import UserProfile


DB_PATH = os.environ.get("CALORIE_COMPASS_DB", "profiles.db")


def get_connection() -> sqlite3.Connection:
    """Return a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the profiles table if it doesn't exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                weight REAL NOT NULL,
                height REAL NOT NULL,
                age INTEGER NOT NULL,
                bmi REAL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_profile(profile: UserProfile) -> int:
    """Insert a new profile and return its row ID."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO profiles (name, weight, height, age, bmi, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                profile.name,
                profile.weight,
                profile.height,
                profile.age,
                profile.bmi,
                profile.created_at,
            ),
        )
        conn.commit()
        return cursor.lastrowid


def get_all_profiles() -> List[UserProfile]:
    """Fetch all stored profiles, newest first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM profiles ORDER BY created_at DESC"
        ).fetchall()

    return [
        UserProfile(
            id=row["id"],
            name=row["name"],
            weight=row["weight"],
            height=row["height"],
            age=row["age"],
            bmi=row["bmi"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


def delete_profile(profile_id: int) -> bool:
    """Delete a profile by ID. Returns True if a row was deleted."""
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        conn.commit()
        return cursor.rowcount > 0