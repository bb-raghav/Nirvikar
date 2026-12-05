import asyncio
import logging
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import get_settings
from app.schemas.product import (
    ManualNutritionInput,
    NormalizedProduct,
    NutrientValue,
    NutritionInfo,
    ProductImages,
    ProductSearchItem,
    ProductSearchResponse,
)

logger = logging.getLogger(__name__)


class OpenFoodFactsError(Exception):
    """Raised when the Open Food Facts API fails or returns an invalid response."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class ProductNotFoundError(Exception):
    """Raised when a product barcode does not exist in Open Food Facts."""


def _safe_float(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
        if num < 0:
            return None
        return round(num, 3)
    except (TypeError, ValueError):
        return None


def _clean_tags(tags: Any) -> List[str]:
    if not isinstance(tags, list):
        return []
    cleaned: List[str] = []
    for tag in tags:
        if not isinstance(tag, str):
            continue
        item = tag.split(":", 1)[-1].replace("-", " ").strip()
        if item and item not in cleaned:
            cleaned.append(item)
    return cleaned


def _split_csv(text: Any) -> List[str]:
    if not isinstance(text, str) or not text.strip():
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def _parse_brands(value: Any) -> List[str]:
    """Normalize brands whether returned as a CSV string or Search-a-licious tag list."""
    if isinstance(value, list):
        cleaned: List[str] = []
        for item in value:
            if not isinstance(item, str):
                continue
            brand = item.split(":", 1)[-1].strip()
            if brand and brand not in cleaned:
                cleaned.append(brand)
        return cleaned
    return _split_csv(value)


def _make_nutrient(value: Optional[float], unit: str, note: Optional[str] = None) -> NutrientValue:
    if value is None:
        return NutrientValue(value=None, unit=unit, available=False, note=note)
    return NutrientValue(value=round(value, 2), unit=unit, available=True, note=note)


def _normalize_nutriments(raw: Dict[str, Any]) -> NutritionInfo:
    nutriments = raw.get("nutriments")
    if not isinstance(nutriments, dict):
        nutriments = {}

    # Energy (kcal per 100g)
    energy_note: Optional[str] = None
    energy_kcal_val = _safe_float(nutriments.get("energy-kcal_100g"))
    if energy_kcal_val is None:
        energy_kcal_val = _safe_float(nutriments.get("energy-kcal"))
    if energy_kcal_val is None:
        kj_val = _safe_float(nutriments.get("energy-kj_100g")) or _safe_float(
            nutriments.get("energy_100g")
        )
        energy_unit = str(nutriments.get("energy_unit", "")).lower()
        if kj_val is not None and energy_unit != "kcal":
            energy_kcal_val = round(kj_val / 4.184, 1)
            energy_note = "Converted from kJ"

    protein_val = _safe_float(nutriments.get("proteins_100g"))
    carbs_val = _safe_float(nutriments.get("carbohydrates_100g"))
    sugars_val = _safe_float(nutriments.get("sugars_100g"))
    added_sugars_val = _safe_float(nutriments.get("added-sugars_100g"))
    fat_val = _safe_float(nutriments.get("fat_100g"))
    sat_fat_val = _safe_float(nutriments.get("saturated-fat_100g"))
    trans_fat_val = _safe_float(nutriments.get("trans-fat_100g"))
    fibre_val = _safe_float(nutriments.get("fiber_100g"))
    salt_val = _safe_float(nutriments.get("salt_100g"))

    # Sodium in mg per 100g (OFF stores sodium_100g in grams)
    sodium_note: Optional[str] = None
    sodium_raw = _safe_float(nutriments.get("sodium_100g"))
    sodium_mg_val: Optional[float] = None
    if sodium_raw is not None:
        sodium_unit = str(nutriments.get("sodium_unit", "g")).lower()
        sodium_mg_val = sodium_raw if sodium_unit == "mg" else round(sodium_raw * 1000.0, 1)
    elif salt_val is not None:
        # 1g salt ≈ 400mg sodium (salt = sodium * 2.5)
        sodium_mg_val = round((salt_val / 2.5) * 1000.0, 1)
        sodium_note = "Derived from salt (sodium = salt / 2.5)"

    fields: List[Tuple[str, NutrientValue]] = [
        ("energy_kcal", _make_nutrient(energy_kcal_val, "kcal", energy_note)),
        ("protein_g", _make_nutrient(protein_val, "g")),
        ("carbohydrates_g", _make_nutrient(carbs_val, "g")),
        ("total_sugar_g", _make_nutrient(sugars_val, "g")),
        ("added_sugar_g", _make_nutrient(added_sugars_val, "g")),
        ("total_fat_g", _make_nutrient(fat_val, "g")),
        ("saturated_fat_g", _make_nutrient(sat_fat_val, "g")),
        ("trans_fat_g", _make_nutrient(trans_fat_val, "g")),
        ("dietary_fibre_g", _make_nutrient(fibre_val, "g")),
        ("sodium_mg", _make_nutrient(sodium_mg_val, "mg", sodium_note)),
        ("salt_g", _make_nutrient(salt_val, "g")),
    ]

    unavailable_fields = [name for name, nv in fields if not nv.available]
    available_count = len(fields) - len(unavailable_fields)

    if available_count == 0:
        completeness = "unavailable"
    elif available_count >= 8:
        completeness = "complete"
    else:
        completeness = "partial"

    return NutritionInfo(
        serving_size=raw.get("serving_size") or None,
        energy_kcal=fields[0][1],
        protein_g=fields[1][1],
        carbohydrates_g=fields[2][1],
        total_sugar_g=fields[3][1],
        added_sugar_g=fields[4][1],
        total_fat_g=fields[5][1],
        saturated_fat_g=fields[6][1],
        trans_fat_g=fields[7][1],
        dietary_fibre_g=fields[8][1],
        sodium_mg=fields[9][1],
        salt_g=fields[10][1],
        available_nutrient_count=available_count,
        total_tracked_nutrients=len(fields),
        unavailable_fields=unavailable_fields,
        completeness_status=completeness,
    )


def normalize_off_product(raw: Dict[str, Any]) -> NormalizedProduct:
    """Normalize a raw Open Food Facts product object into a clean frontend-friendly schema."""
    barcode = str(raw.get("code") or raw.get("_id") or "").strip()
    name = (
        raw.get("product_name_en")
        or raw.get("product_name")
        or raw.get("generic_name_en")
        or raw.get("generic_name")
        or "Unnamed Product"
    ).strip()

    brands = _parse_brands(raw.get("brands"))
    if not brands and raw.get("brands_tags"):
        brands = _clean_tags(raw.get("brands_tags"))
    brand_display = ", ".join(brands) if brands else None

    ingredients_text = (
        raw.get("ingredients_text_en")
        or raw.get("ingredients_text")
        or None
    )
    if isinstance(ingredients_text, str):
        ingredients_text = ingredients_text.strip() or None

    allergens = _clean_tags(raw.get("allergens_tags"))
    if not allergens and isinstance(raw.get("allergens_from_ingredients"), str):
        allergens = _clean_tags(_split_csv(raw.get("allergens_from_ingredients")))

    traces = _clean_tags(raw.get("traces_tags"))
    additives = _clean_tags(raw.get("additives_tags"))
    categories = _clean_tags(raw.get("categories_tags") or raw.get("categories"))[:6]
    countries = _clean_tags(raw.get("countries_tags") or raw.get("countries"))[:6]

    images = ProductImages(
        front_url=raw.get("image_front_url") or raw.get("image_url") or None,
        thumbnail_url=raw.get("image_front_small_url") or raw.get("image_small_url") or None,
        ingredients_url=raw.get("image_ingredients_url") or None,
        nutrition_url=raw.get("image_nutrition_url") or None,
    )

    nutriscore = raw.get("nutriscore_grade") or raw.get("nutrition_grades")
    if isinstance(nutriscore, str):
        nutriscore = nutriscore.strip().lower()
        if nutriscore in {"", "unknown", "not-applicable"}:
            nutriscore = None
    else:
        nutriscore = None

    nova_group_raw = raw.get("nova_group")
    try:
        nova_group = int(nova_group_raw) if nova_group_raw is not None else None
        if nova_group not in {1, 2, 3, 4}:
            nova_group = None
    except (TypeError, ValueError):
        nova_group = None

    nutrition = _normalize_nutriments(raw)

    return NormalizedProduct(
        id=barcode or name.lower().replace(" ", "-"),
        barcode=barcode,
        name=name,
        brands=brands,
        brand_display=brand_display,
        categories=categories,
        quantity=raw.get("quantity") or None,
        countries=countries,
        images=images,
        ingredients_text=ingredients_text,
        ingredients_available=bool(ingredients_text),
        allergens=allergens,
        traces=traces,
        additives=additives,
        nutrition=nutrition,
        nutriscore_grade=nutriscore,
        nova_group=nova_group,
        source="Open Food Facts",
        source_url=f"https://world.openfoodfacts.org/product/{barcode}" if barcode else None,
    )


def build_manual_product(data: ManualNutritionInput) -> NormalizedProduct:
    """Build a NormalizedProduct from manual user-supplied label values."""
    fields: List[Tuple[str, NutrientValue]] = [
        ("energy_kcal", _make_nutrient(data.energy_kcal, "kcal")),
        ("protein_g", _make_nutrient(data.protein_g, "g")),
        ("carbohydrates_g", _make_nutrient(data.carbohydrates_g, "g")),
        ("total_sugar_g", _make_nutrient(data.total_sugar_g, "g")),
        ("added_sugar_g", _make_nutrient(data.added_sugar_g, "g")),
        ("total_fat_g", _make_nutrient(data.total_fat_g, "g")),
        ("saturated_fat_g", _make_nutrient(data.saturated_fat_g, "g")),
        ("trans_fat_g", _make_nutrient(data.trans_fat_g, "g")),
        ("dietary_fibre_g", _make_nutrient(data.dietary_fibre_g, "g")),
        ("sodium_mg", _make_nutrient(data.sodium_mg, "mg")),
        (
            "salt_g",
            _make_nutrient(
                round((data.sodium_mg / 1000.0) * 2.5, 2) if data.sodium_mg is not None else None,
                "g",
                "Derived from sodium (salt = sodium * 2.5)" if data.sodium_mg is not None else None,
            ),
        ),
    ]
    unavailable_fields = [name for name, nv in fields if not nv.available]
    available_count = len(fields) - len(unavailable_fields)
    completeness = (
        "unavailable"
        if available_count == 0
        else ("complete" if available_count >= 8 else "partial")
    )

    nutrition = NutritionInfo(
        serving_size=data.serving_size,
        energy_kcal=fields[0][1],
        protein_g=fields[1][1],
        carbohydrates_g=fields[2][1],
        total_sugar_g=fields[3][1],
        added_sugar_g=fields[4][1],
        total_fat_g=fields[5][1],
        saturated_fat_g=fields[6][1],
        trans_fat_g=fields[7][1],
        dietary_fibre_g=fields[8][1],
        sodium_mg=fields[9][1],
        salt_g=fields[10][1],
        available_nutrient_count=available_count,
        total_tracked_nutrients=len(fields),
        unavailable_fields=unavailable_fields,
        completeness_status=completeness,
    )

    return NormalizedProduct(
        id="manual-input",
        barcode="manual",
        name=data.name.strip(),
        brands=[data.brand.strip()] if data.brand else [],
        brand_display=data.brand.strip() if data.brand else None,
        ingredients_text=data.ingredients_text.strip() if data.ingredients_text else None,
        ingredients_available=bool(data.ingredients_text and data.ingredients_text.strip()),
        allergens=[a.strip() for a in data.allergens if a.strip()],
        nutrition=nutrition,
        source="User-provided nutrition label",
    )


class OpenFoodFactsService:
    """Async client for Open Food Facts product search and barcode lookup."""

    _PRODUCT_FIELDS = ",".join(
        [
            "code",
            "product_name",
            "product_name_en",
            "generic_name",
            "generic_name_en",
            "brands",
            "categories_tags",
            "countries_tags",
            "quantity",
            "serving_size",
            "image_url",
            "image_front_url",
            "image_front_small_url",
            "image_small_url",
            "image_ingredients_url",
            "image_nutrition_url",
            "ingredients_text",
            "ingredients_text_en",
            "allergens_tags",
            "allergens_from_ingredients",
            "traces_tags",
            "additives_tags",
            "nutriments",
            "nutriscore_grade",
            "nutrition_grades",
            "nova_group",
        ]
    )

    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.OPENFOODFACTS_BASE_URL.rstrip("/")
        self.search_url = settings.OPENFOODFACTS_SEARCH_URL.rstrip("/")
        self.headers = {"User-Agent": settings.OPENFOODFACTS_USER_AGENT}

    async def search_products(
        self, query: str, page: int = 1, page_size: int = 10
    ) -> ProductSearchResponse:
        """Search products by product name, brand, or barcode."""
        cleaned_query = query.strip()
        if not cleaned_query:
            return ProductSearchResponse(
                query=query,
                page=page,
                page_size=page_size,
                total_count=0,
                returned_count=0,
                results=[],
                message="Please provide a search query.",
            )

        # If query looks like a barcode, try direct lookup first
        if cleaned_query.isdigit() and 8 <= len(cleaned_query) <= 14:
            try:
                product = await self.get_product_by_barcode(cleaned_query)
                item = ProductSearchItem(
                    id=product.id,
                    barcode=product.barcode,
                    name=product.name,
                    brand_display=product.brand_display,
                    quantity=product.quantity,
                    thumbnail_url=product.images.thumbnail_url or product.images.front_url,
                    nutriscore_grade=product.nutriscore_grade,
                    nutrition_completeness=product.nutrition.completeness_status,
                    allergens=product.allergens,
                )
                return ProductSearchResponse(
                    query=cleaned_query,
                    page=1,
                    page_size=page_size,
                    total_count=1,
                    returned_count=1,
                    results=[item],
                )
            except ProductNotFoundError:
                pass

        params = {
            "q": cleaned_query,
            "page": page,
            "page_size": page_size,
            "fields": self._PRODUCT_FIELDS,
        }

        try:
            async with httpx.AsyncClient(timeout=15.0, headers=self.headers) as client:
                # Use Search-a-licious for true full-text/brand search; v2/search ignores search_terms.
                for attempt in range(3):
                    resp = await client.get(self.search_url, params=params)
                    if resp.status_code in {429, 500, 502, 503, 504} and attempt < 2:
                        retry_after = resp.headers.get("Retry-After")
                        try:
                            delay = min(max(float(retry_after), 0.0), 4.0) if retry_after else 0.75 * (2 ** attempt)
                        except ValueError:
                            delay = 0.75 * (2 ** attempt)
                        logger.info(
                            "Open Food Facts search returned HTTP %s; retrying in %.2fs (attempt %s/3)",
                            resp.status_code,
                            delay,
                            attempt + 1,
                        )
                        await asyncio.sleep(delay)
                        continue
                    if resp.status_code == 503:
                        raise OpenFoodFactsError(
                            "Open Food Facts search is temporarily unavailable (HTTP 503), often due to service load or rate limits. Please try again shortly.",
                            status_code=503,
                        )
                    if resp.status_code == 429:
                        raise OpenFoodFactsError(
                            "Open Food Facts search is rate-limited. Please wait a moment and try again.",
                            status_code=429,
                        )
                    resp.raise_for_status()
                    payload = resp.json()
                    break
        except httpx.TimeoutException as exc:
            logger.warning("Open Food Facts search timeout for '%s': %s", cleaned_query, exc)
            raise OpenFoodFactsError("Open Food Facts request timed out.", status_code=504) from exc
        except OpenFoodFactsError:
            raise
        except httpx.HTTPError as exc:
            logger.warning("Open Food Facts search error for '%s': %s", cleaned_query, exc)
            raise OpenFoodFactsError(
                "Unable to reach Open Food Facts search service.", status_code=502
            ) from exc
        except ValueError as exc:
            logger.warning("Invalid Open Food Facts search response for '%s': %s", cleaned_query, exc)
            raise OpenFoodFactsError(
                "Open Food Facts returned an invalid search response.", status_code=502
            ) from exc

        raw_products = payload.get("hits") or payload.get("products") or []
        results: List[ProductSearchItem] = []
        for raw in raw_products:
            if not isinstance(raw, dict):
                continue
            barcode = str(raw.get("code") or "").strip()
            name = (
                raw.get("product_name_en")
                or raw.get("product_name")
                or raw.get("generic_name")
                or ""
            ).strip()
            if not barcode or not name:
                continue
            normalized = normalize_off_product(raw)
            results.append(
                ProductSearchItem(
                    id=normalized.id,
                    barcode=normalized.barcode,
                    name=normalized.name,
                    brand_display=normalized.brand_display,
                    quantity=normalized.quantity,
                    thumbnail_url=normalized.images.thumbnail_url or normalized.images.front_url,
                    nutriscore_grade=normalized.nutriscore_grade,
                    nutrition_completeness=normalized.nutrition.completeness_status,
                    allergens=normalized.allergens,
                )
            )

        total_count = int(payload.get("count") or len(results))
        message = None
        if not results:
            message = f"No food products found matching '{cleaned_query}' in Open Food Facts."

        return ProductSearchResponse(
            query=cleaned_query,
            page=page,
            page_size=page_size,
            total_count=total_count,
            returned_count=len(results),
            results=results,
            message=message,
        )

    async def get_product_by_barcode(self, barcode: str) -> NormalizedProduct:
        """Fetch and normalize a single product by barcode."""
        cleaned = barcode.strip()
        if not cleaned or not cleaned.replace("-", "").isalnum():
            raise OpenFoodFactsError("Invalid barcode format.", status_code=400)

        url = f"{self.base_url}/api/v2/product/{cleaned}"
        params = {"fields": self._PRODUCT_FIELDS}

        try:
            async with httpx.AsyncClient(timeout=15.0, headers=self.headers) as client:
                resp = await client.get(url, params=params)
                if resp.status_code == 404:
                    raise ProductNotFoundError(f"Product with barcode '{cleaned}' not found.")
                resp.raise_for_status()
                payload = resp.json()
        except ProductNotFoundError:
            raise
        except httpx.TimeoutException as exc:
            logger.warning("Open Food Facts barcode timeout for '%s': %s", cleaned, exc)
            raise OpenFoodFactsError("Open Food Facts request timed out.", status_code=504) from exc
        except httpx.HTTPError as exc:
            logger.warning("Open Food Facts barcode error for '%s': %s", cleaned, exc)
            raise OpenFoodFactsError(
                "Unable to reach Open Food Facts product service.", status_code=502
            ) from exc

        if payload.get("status") == 0 or not payload.get("product"):
            raise ProductNotFoundError(
                f"Product with barcode '{cleaned}' is unavailable in Open Food Facts."
            )

        raw_product = payload["product"]
        if not raw_product.get("code"):
            raw_product["code"] = cleaned

        return normalize_off_product(raw_product)
