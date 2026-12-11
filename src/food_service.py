"""Open Food Facts lookup service.

Wraps the :mod:`openfoodfacts` SDK and maps its responses to
:class:`src.models.FoodProduct` instances. All SDK calls are wrapped in
try/except so that network or SDK errors never propagate to the GUI.
"""

from __future__ import annotations

from openfoodfacts import API

from .models import FoodProduct

# Nutriment keys used by the Open Food Facts API (per 100g).
ENERGY_KCAL_KEY = "energy-kcal_100g"
ENERGY_KJ_KEY = "energy_100g"
PROTEIN_KEY = "proteins_100g"
CARBS_KEY = "carbohydrates_100g"
FAT_KEY = "fat_100g"

KJ_PER_KCAL = 4.184


def _safe_float(value: object) -> float:
    """Coerce a nutriment value to float, returning 0.0 for missing/invalid data."""
    if not isinstance(value, (int, float, str)):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _map_product(raw: dict) -> FoodProduct:
    """Map an Open Food Facts product dict to a :class:`FoodProduct`."""
    nutriments = raw.get("nutriments") or {}
    energy_kcal = _safe_float(nutriments.get(ENERGY_KCAL_KEY))
    if energy_kcal == 0.0:
        # Fall back to kJ value (kJ / 4.184 = kcal).
        energy_kj = _safe_float(nutriments.get(ENERGY_KJ_KEY))
        if energy_kj > 0.0:
            energy_kcal = energy_kj / KJ_PER_KCAL

    brands = raw.get("brands") or []
    if isinstance(brands, str):
        brand = brands
    elif isinstance(brands, (list, tuple)):
        brand = ", ".join(str(b) for b in brands if b)
    else:
        brand = str(brands) if brands else ""

    return FoodProduct(
        code=str(raw.get("code") or ""),
        name=str(raw.get("product_name") or ""),
        brand=brand,
        calories_per_100g=energy_kcal,
        protein_per_100g=_safe_float(nutriments.get(PROTEIN_KEY)),
        carbs_per_100g=_safe_float(nutriments.get(CARBS_KEY)),
        fat_per_100g=_safe_float(nutriments.get(FAT_KEY)),
        serving_size=str(raw.get("serving_size") or ""),
    )


class FoodService:
    """Look up food products on Open Food Facts.

    Parameters
    ----------
    user_agent:
        User agent string sent with every SDK request.
    """

    def __init__(self, user_agent: str = "CalorieCompass/1.0") -> None:
        # timeout so network failures surface quickly instead of hanging.
        self.api = API(user_agent=user_agent, timeout=10)

    def search_by_barcode(self, barcode: str) -> FoodProduct | None:
        """Look up a product by barcode.

        Returns the matched :class:`FoodProduct`, or ``None`` if no product
        is found or an error occurs.
        """
        try:
            raw = self.api.product.get(barcode)
            if not raw:
                return None
            return _map_product(raw)
        except Exception:  # noqa: BLE001 - SDK errors must not reach the GUI
            return None

    def search_by_name(self, query: str, page_size: int = 10) -> list[FoodProduct]:
        """Search products by name/text.

        Returns a list of :class:`FoodProduct` instances (possibly empty).
        Never raises to the caller.
        """
        try:
            raw_results = self.api.product.search(query=query, page_size=page_size)
            if not isinstance(raw_results, dict):
                return []
            hits = raw_results.get("hits") or []
            if not isinstance(hits, list):
                return []
            products: list[FoodProduct] = []
            for hit in hits:
                if isinstance(hit, dict):
                    products.append(_map_product(hit))
            return products
        except Exception:  # noqa: BLE001 - SDK errors must not reach the GUI
            return []
