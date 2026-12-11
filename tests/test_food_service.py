"""Unit tests for the Open Food Facts food service.

``FoodService`` wraps the :mod:`openfoodfacts` SDK, which makes real HTTP
requests. The SDK calls are mocked here so the tests run offline and never
hit the network.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.food_service import FoodService
from src.models import FoodProduct


@pytest.fixture
def food_service() -> FoodService:
    """Return a :class:`FoodService` whose SDK calls can be mocked."""
    return FoodService()


def _barcode_payload(
    code: str = "1234567890123",
    name: str = "Test Cereal",
    brands: object = ["TestBrand", "OtherBrand"],
    nutriments: dict | None = None,
    serving_size: str = "100 g",
) -> dict:
    """Build an Open Food Facts product dict as returned by the SDK."""
    if nutriments is None:
        nutriments = {
            "energy-kcal_100g": 380.0,
            "proteins_100g": 7.5,
            "carbohydrates_100g": 80.0,
            "fat_100g": 3.0,
        }
    return {
        "code": code,
        "product_name": name,
        "brands": brands,
        "nutriments": nutriments,
        "serving_size": serving_size,
    }


class TestSearchByBarcode:
    def test_returns_product_when_sdk_returns_valid_product(
        self, food_service: FoodService
    ) -> None:
        food_service.api.product.get = MagicMock(return_value=_barcode_payload())

        product = food_service.search_by_barcode("1234567890123")

        assert isinstance(product, FoodProduct)
        assert product.code == "1234567890123"
        assert product.name == "Test Cereal"
        assert product.brand == "TestBrand, OtherBrand"
        assert product.calories_per_100g == 380.0
        assert product.protein_per_100g == 7.5
        assert product.carbs_per_100g == 80.0
        assert product.fat_per_100g == 3.0
        assert product.serving_size == "100 g"

    def test_returns_none_when_product_not_found(
        self, food_service: FoodService
    ) -> None:
        food_service.api.product.get = MagicMock(return_value=None)

        product = food_service.search_by_barcode("0000000000000")

        assert product is None

    def test_returns_none_when_sdk_raises(
        self, food_service: FoodService
    ) -> None:
        food_service.api.product.get = MagicMock(
            side_effect=ConnectionError("network unreachable")
        )

        product = food_service.search_by_barcode("1234567890123")

        assert product is None


class TestSearchByName:
    def test_returns_list_of_products_when_sdk_returns_results(
        self, food_service: FoodService
    ) -> None:
        food_service.api.product.search = MagicMock(
            return_value={
                "hits": [
                    _barcode_payload(code="111"),
                    _barcode_payload(code="222", name="Second Product"),
                ]
            }
        )

        products = food_service.search_by_name("cereal")

        assert len(products) == 2
        assert all(isinstance(p, FoodProduct) for p in products)
        assert products[0].code == "111"
        assert products[0].name == "Test Cereal"
        assert products[1].code == "222"
        assert products[1].name == "Second Product"

    def test_returns_empty_list_when_sdk_returns_empty_results(
        self, food_service: FoodService
    ) -> None:
        food_service.api.product.search = MagicMock(return_value={"hits": []})

        products = food_service.search_by_name("nothing")

        assert products == []

    def test_returns_empty_list_when_sdk_raises(
        self, food_service: FoodService
    ) -> None:
        food_service.api.product.search = MagicMock(
            side_effect=ConnectionError("network unreachable")
        )

        products = food_service.search_by_name("cereal")

        assert products == []


class TestNutrimentMapping:
    def test_energy_kcal_used_directly(self, food_service: FoodService) -> None:
        payload = _barcode_payload(
            nutriments={
                "energy-kcal_100g": 380.0,
                # energy_100g is ignored when energy-kcal_100g is present.
                "energy_100g": 1590.0,
                "proteins_100g": 7.5,
                "carbohydrates_100g": 80.0,
                "fat_100g": 3.0,
            }
        )
        food_service.api.product.get = MagicMock(return_value=payload)

        product = food_service.search_by_barcode("1234567890123")

        assert product.calories_per_100g == 380.0

    def test_energy_kj_falls_back_to_kcal(self, food_service: FoodService) -> None:
        payload = _barcode_payload(
            nutriments={
                # energy-kcal_100g absent -> fall back to kJ.
                "energy_100g": 836.8,  # 836.8 kJ / 4.184 = 200 kcal
                "proteins_100g": 0.0,
                "carbohydrates_100g": 0.0,
                "fat_100g": 0.0,
            }
        )
        food_service.api.product.get = MagicMock(return_value=payload)

        product = food_service.search_by_barcode("1234567890123")

        assert product.calories_per_100g == pytest.approx(200.0)

    def test_missing_nutriments_default_to_zero(
        self, food_service: FoodService
    ) -> None:
        payload = _barcode_payload(nutriments={})
        food_service.api.product.get = MagicMock(return_value=payload)

        product = food_service.search_by_barcode("1234567890123")

        assert product.calories_per_100g == 0.0
        assert product.protein_per_100g == 0.0
        assert product.carbs_per_100g == 0.0
        assert product.fat_per_100g == 0.0


class TestBrandsHandling:
    def test_brands_as_list_are_joined(self, food_service: FoodService) -> None:
        payload = _barcode_payload(brands=["BrandA", "BrandB"])
        food_service.api.product.get = MagicMock(return_value=payload)

        product = food_service.search_by_barcode("1234567890123")

        assert product.brand == "BrandA, BrandB"

    def test_brands_as_string_are_used_as_is(
        self, food_service: FoodService
    ) -> None:
        payload = _barcode_payload(brands="SingleBrand")
        food_service.api.product.get = MagicMock(return_value=payload)

        product = food_service.search_by_barcode("1234567890123")

        assert product.brand == "SingleBrand"


class TestFoodProduct:
    def test_defaults(self) -> None:
        product = FoodProduct()
        assert product.code == ""
        assert product.name == ""
        assert product.brand == ""
        assert product.calories_per_100g == 0.0
        assert product.protein_per_100g == 0.0
        assert product.carbs_per_100g == 0.0
        assert product.fat_per_100g == 0.0
        assert product.serving_size == ""

    def test_field_values(self) -> None:
        product = FoodProduct(
            code="9990001112223",
            name="Crispy Oats",
            brand="OatyBrand",
            calories_per_100g=420.0,
            protein_per_100g=9.0,
            carbs_per_100g=78.0,
            fat_per_100g=5.0,
            serving_size="30 g",
        )
        assert product.code == "9990001112223"
        assert product.name == "Crispy Oats"
        assert product.brand == "OatyBrand"
        assert product.calories_per_100g == 420.0
        assert product.protein_per_100g == 9.0
        assert product.carbs_per_100g == 78.0
        assert product.fat_per_100g == 5.0
        assert product.serving_size == "30 g"
