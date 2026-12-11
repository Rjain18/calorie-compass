"""Data models for the Calorie Compass app."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class UserProfile:
    """Represents a saved user profile."""

    id: Optional[int] = None
    name: str = ""
    weight: float = 0.0  # kg
    height: float = 0.0  # cm
    age: int = 0
    bmi: Optional[float] = None
    created_at: str = ""

    def __post_init__(self) -> None:
        if not self.created_at:
            self.created_at = datetime.now().isoformat(timespec="microseconds")

    @property
    def height_m(self) -> float:
        """Height in meters."""
        return self.height / 100.0

    def calculate_bmi(self) -> Optional[float]:
        """Calculate BMI from weight (kg) and height (cm)."""
        if self.height <= 0:
            return None
        return round(self.weight / (self.height_m ** 2), 2)

    @property
    def bmi_category(self) -> str:
        """Return a human-readable BMI category."""
        if self.bmi is None:
            return "Unknown"
        if self.bmi < 18.5:
            return "Underweight"
        if self.bmi < 25:
            return "Normal weight"
        if self.bmi < 30:
            return "Overweight"
        return "Obese"


def validate_profile(name: str, weight: float, height: float, age: int) -> tuple[bool, str]:
    """Validate user input. Returns (is_valid, error_message)."""
    if not name or not name.strip():
        return False, "Name is required."
    if weight <= 0 or weight > 500:
        return False, "Weight must be between 0 and 500 kg."
    if height <= 0 or height > 300:
        return False, "Height must be between 0 and 300 cm."
    if age <= 0 or age > 120:
        return False, "Age must be between 0 and 120 years."
    return True, ""


@dataclass
class FoodProduct:
    """Represents a food product from Open Food Facts."""

    code: str = ""           # barcode
    name: str = ""
    brand: str = ""
    calories_per_100g: float = 0.0   # kcal
    protein_per_100g: float = 0.0    # g
    carbs_per_100g: float = 0.0      # g
    fat_per_100g: float = 0.0        # g
    serving_size: str = ""


@dataclass
class WeightLog:
    """Represents a single daily weight entry linked to a profile."""

    id: Optional[int] = None
    profile_id: int = 0
    date: str = ""  # YYYY-MM-DD
    weight: float = 0.0  # kg

    def __post_init__(self) -> None:
        if not self.date:
            self.date = datetime.now().date().isoformat()