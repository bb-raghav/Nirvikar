from app.schemas.product import ManualNutritionInput
from app.services.nutrition_analyzer import NutritionAnalyzerService
from app.services.openfoodfacts import build_manual_product, normalize_off_product


def test_missing_nutrients_marked_unavailable_never_zero():
    """Missing nutrition fields must be unavailable (None), never treated as zero."""
    raw = {
        "code": "8901234567890",
        "product_name": "Mystery Snack",
        "nutriments": {
            "energy-kcal_100g": 450,
            "sugars_100g": 22.0,
            # fat, saturated-fat, sodium, protein, fiber intentionally missing
        },
    }
    product = normalize_off_product(raw)
    assert product.nutrition.energy_kcal.available is True
    assert product.nutrition.energy_kcal.value == 450.0
    assert product.nutrition.sodium_mg.available is False
    assert product.nutrition.sodium_mg.value is None
    assert "sodium_mg" in product.nutrition.unavailable_fields

    assessment = NutritionAnalyzerService().assess(product)
    assert assessment.overall_assessment == "insufficient_data"
    assert "Sodium" in assessment.unavailable_nutrients
    sodium_ind = next(i for i in assessment.nutrient_breakdown if i.nutrient == "sodium_mg")
    assert sodium_ind.status == "unavailable"
    assert sodium_ind.value is None


def test_high_concern_nutrients_and_ingredients_flagged():
    """Verify deterministic thresholds for high sugar, saturated fat, sodium, and palm oil."""
    product = build_manual_product(
        ManualNutritionInput(
            name="Sweet Salty Biscuit",
            brand="DemoBrand",
            ingredients_text="Refined wheat flour, sugar, palm oil, salt, maltodextrin",
            allergens=["wheat"],
            energy_kcal=480,
            protein_g=6.0,
            carbohydrates_g=65.0,
            total_sugar_g=24.0,
            added_sugar_g=20.0,
            total_fat_g=20.0,
            saturated_fat_g=9.5,
            trans_fat_g=0.0,
            dietary_fibre_g=2.0,
            sodium_mg=650.0,
        )
    )
    assessment = NutritionAnalyzerService().assess(product)
    assert assessment.overall_assessment == "high_concern"

    concerning_keys = {c.nutrient for c in assessment.concerning_values}
    assert {"energy_kcal", "total_sugar_g", "added_sugar_g", "total_fat_g", "saturated_fat_g", "sodium_mg"}.issubset(concerning_keys)
    assert any("palm oil" in flag.lower() for flag in assessment.ingredient_flags)
    assert any("wheat" in warn.lower() for warn in assessment.allergen_warnings)


def test_favorable_product_with_high_protein_and_fibre():
    """Verify favorable classification when nutrients are low-risk and protein/fibre are high."""
    product = build_manual_product(
        ManualNutritionInput(
            name="Roasted Chana",
            energy_kcal=115,
            protein_g=19.0,
            carbohydrates_g=14.0,
            total_sugar_g=2.0,
            total_fat_g=2.5,
            saturated_fat_g=0.5,
            dietary_fibre_g=8.5,
            sodium_mg=50.0,
        )
    )
    assessment = NutritionAnalyzerService().assess(product)
    assert assessment.overall_assessment == "favorable"
    pos_keys = {p.nutrient for p in assessment.positive_attributes}
    assert "protein_g" in pos_keys
    assert "dietary_fibre_g" in pos_keys
