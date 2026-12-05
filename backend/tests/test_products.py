from unittest.mock import AsyncMock, patch

from app.schemas.product import ProductSearchItem, ProductSearchResponse
from app.services.openfoodfacts import ProductNotFoundError, normalize_off_product


SAMPLE_OFF_RAW = {
    "code": "8901058000290",
    "product_name": "Maggi 2-Minute Noodles",
    "brands": "Maggi, Nestle",
    "quantity": "70 g",
    "serving_size": "70 g",
    "image_front_url": "https://images.openfoodfacts.org/example.jpg",
    "ingredients_text": "Wheat flour, palm oil, salt, spices",
    "allergens_tags": ["en:gluten"],
    "nutriments": {
        "energy-kcal_100g": 427,
        "proteins_100g": 8.2,
        "carbohydrates_100g": 63.5,
        "sugars_100g": 2.1,
        "fat_100g": 15.7,
        "saturated-fat_100g": 7.5,
        "fiber_100g": 3.4,
        "sodium_100g": 1.04,
    },
    "nutriscore_grade": "d",
    "nova_group": 4,
}


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "integrations" in data


def test_cors_allows_file_and_local_origins_in_dev(client):
    for origin in ("null", "http://localhost:5500", "http://localhost:5173"):
        res = client.get("/health", headers={"Origin": origin})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == origin


def test_search_products_endpoint(client):
    mock_resp = ProductSearchResponse(
        query="maggi",
        page=1,
        page_size=10,
        total_count=1,
        returned_count=1,
        results=[
            ProductSearchItem(
                id="8901058000290",
                barcode="8901058000290",
                name="Maggi 2-Minute Noodles",
                brand_display="Maggi, Nestle",
                quantity="70 g",
                nutrition_completeness="complete",
                allergens=["gluten"],
            )
        ],
    )
    with patch(
        "app.api.products.OpenFoodFactsService.search_products",
        new=AsyncMock(return_value=mock_resp),
    ):
        res = client.get("/api/products/search?q=maggi")
    assert res.status_code == 200
    body = res.json()
    assert body["returned_count"] == 1
    assert body["results"][0]["barcode"] == "8901058000290"


def test_get_product_by_barcode_not_found(client):
    with patch(
        "app.api.products.OpenFoodFactsService.get_product_by_barcode",
        new=AsyncMock(side_effect=ProductNotFoundError("Product not found")),
    ):
        res = client.get("/api/products/0000000000000")
    assert res.status_code == 404


def test_get_product_nutrition_endpoint(client):
    product = normalize_off_product(SAMPLE_OFF_RAW)
    with patch(
        "app.api.products.OpenFoodFactsService.get_product_by_barcode",
        new=AsyncMock(return_value=product),
    ):
        res = client.get("/api/products/8901058000290/nutrition")
    assert res.status_code == 200
    data = res.json()
    assert data["barcode"] == "8901058000290"
    assert data["nutrition"]["sodium_mg"]["value"] == 1040.0
    assert data["assessment"]["overall_assessment"] == "high_concern"


def test_analyze_manual_product_endpoint(client):
    res = client.post(
        "/api/products/analyze",
        json={
            "manual_product": {
                "name": "Test Oat Bar",
                "brand": "HealthyCo",
                "ingredients_text": "Oats, almonds, honey",
                "energy_kcal": 210,
                "protein_g": 11.0,
                "total_sugar_g": 8.0,
                "total_fat_g": 6.0,
                "saturated_fat_g": 1.0,
                "dietary_fibre_g": 7.0,
                "sodium_mg": 85.0,
            },
            "preferred_language": "en-IN",
            "include_ai_explanation": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "verified_product_info" in data
    assert "calculated_nutritional_indicators" in data
    assert "ai_explanation" in data
    assert data["ai_explanation"]["mock_mode"] is True
    assert data["calculated_nutritional_indicators"]["overall_assessment"] == "favorable"


def test_analyze_missing_both_inputs_returns_400(client):
    res = client.post("/api/products/analyze", json={})
    assert res.status_code == 400
