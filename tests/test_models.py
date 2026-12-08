"""Unit tests for the UserProfile model and validation logic."""

import pytest

from src.models import UserProfile, validate_profile


class TestUserProfile:
    def test_defaults(self) -> None:
        profile = UserProfile()
        assert profile.name == ""
        assert profile.weight == 0.0
        assert profile.height == 0.0
        assert profile.age == 0
        assert profile.bmi is None
        assert profile.created_at != ""

    def test_height_m(self) -> None:
        profile = UserProfile(height=180.0)
        assert profile.height_m == 1.8

    def test_calculate_bmi_normal(self) -> None:
        profile = UserProfile(weight=70.0, height=175.0)
        assert profile.calculate_bmi() == 22.86

    def test_calculate_bmi_underweight(self) -> None:
        profile = UserProfile(weight=50.0, height=175.0)
        assert profile.calculate_bmi() == 16.33

    def test_calculate_bmi_obese(self) -> None:
        profile = UserProfile(weight=120.0, height=170.0)
        assert profile.calculate_bmi() == 41.52

    def test_calculate_bmi_zero_height(self) -> None:
        profile = UserProfile(weight=70.0, height=0.0)
        assert profile.calculate_bmi() is None

    def test_bmi_category_underweight(self) -> None:
        profile = UserProfile(bmi=17.0)
        assert profile.bmi_category == "Underweight"

    def test_bmi_category_normal(self) -> None:
        profile = UserProfile(bmi=22.0)
        assert profile.bmi_category == "Normal weight"

    def test_bmi_category_overweight(self) -> None:
        profile = UserProfile(bmi=27.0)
        assert profile.bmi_category == "Overweight"

    def test_bmi_category_obese(self) -> None:
        profile = UserProfile(bmi=32.0)
        assert profile.bmi_category == "Obese"

    def test_bmi_category_none(self) -> None:
        profile = UserProfile()
        assert profile.bmi_category == "Unknown"


class TestValidateProfile:
    def test_valid_profile(self) -> None:
        is_valid, error = validate_profile("Alice", 65.0, 165.0, 30)
        assert is_valid is True
        assert error == ""

    def test_empty_name(self) -> None:
        is_valid, error = validate_profile("", 65.0, 165.0, 30)
        assert is_valid is False
        assert error == "Name is required."

    def test_whitespace_name(self) -> None:
        is_valid, error = validate_profile("   ", 65.0, 165.0, 30)
        assert is_valid is False

    def test_weight_zero(self) -> None:
        is_valid, error = validate_profile("Alice", 0.0, 165.0, 30)
        assert is_valid is False
        assert "Weight" in error

    def test_weight_too_high(self) -> None:
        is_valid, error = validate_profile("Alice", 600.0, 165.0, 30)
        assert is_valid is False

    def test_height_zero(self) -> None:
        is_valid, error = validate_profile("Alice", 65.0, 0.0, 30)
        assert is_valid is False
        assert "Height" in error

    def test_age_zero(self) -> None:
        is_valid, error = validate_profile("Alice", 65.0, 165.0, 0)
        assert is_valid is False
        assert "Age" in error

    def test_age_too_high(self) -> None:
        is_valid, error = validate_profile("Alice", 65.0, 165.0, 200)
        assert is_valid is False