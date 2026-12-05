from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class NutrientValue(BaseModel):
    """Represents a single nutrient measurement with explicit availability."""

    value: Optional[float] = None
    unit: str
    available: bool
    note: Optional[str] = None


class NutritionInfo(BaseModel):
    """Normalized nutritional profile per 100g/100ml. Missing fields are unavailable, never zero."""

    basis: str = "per 100g/100ml"
    serving_size: Optional[str] = None
    energy_kcal: NutrientValue
    protein_g: NutrientValue
    carbohydrates_g: NutrientValue
    total_sugar_g: NutrientValue
    added_sugar_g: NutrientValue
    total_fat_g: NutrientValue
    saturated_fat_g: NutrientValue
    trans_fat_g: NutrientValue
    dietary_fibre_g: NutrientValue
    sodium_mg: NutrientValue
    salt_g: NutrientValue
    available_nutrient_count: int
    total_tracked_nutrients: int = 11
    unavailable_fields: List[str] = Field(default_factory=list)
    completeness_status: Literal["complete", "partial", "unavailable"]


class ProductImages(BaseModel):
    """Product image URLs."""

    front_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    ingredients_url: Optional[str] = None
    nutrition_url: Optional[str] = None


class NormalizedProduct(BaseModel):
    """Clean, frontend-friendly product model normalized from Open Food Facts."""

    id: str
    barcode: str
    name: str
    brands: List[str] = Field(default_factory=list)
    brand_display: Optional[str] = None
    categories: List[str] = Field(default_factory=list)
    quantity: Optional[str] = None
    countries: List[str] = Field(default_factory=list)
    images: ProductImages = Field(default_factory=ProductImages)
    ingredients_text: Optional[str] = None
    ingredients_available: bool = False
    allergens: List[str] = Field(default_factory=list)
    traces: List[str] = Field(default_factory=list)
    additives: List[str] = Field(default_factory=list)
    nutrition: NutritionInfo
    nutriscore_grade: Optional[str] = None
    nova_group: Optional[int] = None
    source: str = "Open Food Facts"
    source_url: Optional[str] = None


class ProductSearchItem(BaseModel):
    """Lightweight item returned in search listings."""

    id: str
    barcode: str
    name: str
    brand_display: Optional[str] = None
    quantity: Optional[str] = None
    thumbnail_url: Optional[str] = None
    nutriscore_grade: Optional[str] = None
    nutrition_completeness: Literal["complete", "partial", "unavailable"]
    allergens: List[str] = Field(default_factory=list)


class ProductSearchResponse(BaseModel):
    """Response schema for GET /api/products/search."""

    query: str
    page: int
    page_size: int
    total_count: int
    returned_count: int
    results: List[ProductSearchItem]
    message: Optional[str] = None


class NutrientIndicator(BaseModel):
    """Deterministic threshold evaluation for a single nutrient."""

    nutrient: str
    label: str
    value: Optional[float] = None
    unit: str
    status: Literal["low", "moderate", "high", "beneficial", "unavailable"]
    reason: str


class NutritionalAssessment(BaseModel):
    """Deterministic, rule-based nutritional assessment (no AI-invented numbers)."""

    overall_assessment: Literal[
        "favorable",
        "balanced_with_cautions",
        "moderate_concern",
        "high_concern",
        "insufficient_data",
    ]
    overall_summary: str
    concerning_values: List[NutrientIndicator] = Field(default_factory=list)
    positive_attributes: List[NutrientIndicator] = Field(default_factory=list)
    nutrient_breakdown: List[NutrientIndicator] = Field(default_factory=list)
    ingredient_flags: List[str] = Field(default_factory=list)
    allergen_warnings: List[str] = Field(default_factory=list)
    unavailable_nutrients: List[str] = Field(default_factory=list)
    data_completeness_note: str
    methodology: str


class ProductNutritionResponse(BaseModel):
    """Response schema for GET /api/products/{id}/nutrition."""

    product_id: str
    barcode: str
    product_name: str
    brand_display: Optional[str] = None
    nutrition: NutritionInfo
    ingredients_text: Optional[str] = None
    allergens: List[str] = Field(default_factory=list)
    assessment: NutritionalAssessment


class AIProductExplanation(BaseModel):
    """AI-generated consumer explanation separated cleanly from deterministic metrics."""

    summary: str
    concerning_nutrients_explained: List[str] = Field(default_factory=list)
    positive_aspects_explained: List[str] = Field(default_factory=list)
    ingredients_explained: str
    healthier_alternative_suggestions: List[str] = Field(default_factory=list)
    disclaimer: str
    language: str
    model_used: str
    mock_mode: bool = False


class ManualNutritionInput(BaseModel):
    """Optional manual label input if barcode is unavailable in Open Food Facts."""

    name: str = Field(..., min_length=1, max_length=200)
    brand: Optional[str] = None
    serving_size: Optional[str] = None
    ingredients_text: Optional[str] = None
    allergens: List[str] = Field(default_factory=list)
    energy_kcal: Optional[float] = Field(default=None, ge=0)
    protein_g: Optional[float] = Field(default=None, ge=0)
    carbohydrates_g: Optional[float] = Field(default=None, ge=0)
    total_sugar_g: Optional[float] = Field(default=None, ge=0)
    added_sugar_g: Optional[float] = Field(default=None, ge=0)
    total_fat_g: Optional[float] = Field(default=None, ge=0)
    saturated_fat_g: Optional[float] = Field(default=None, ge=0)
    trans_fat_g: Optional[float] = Field(default=None, ge=0)
    dietary_fibre_g: Optional[float] = Field(default=None, ge=0)
    sodium_mg: Optional[float] = Field(default=None, ge=0)


class ProductAnalyzeRequest(BaseModel):
    """Request schema for POST /api/products/analyze."""

    barcode: Optional[str] = Field(
        default=None,
        description="Product barcode to fetch from Open Food Facts.",
    )
    manual_product: Optional[ManualNutritionInput] = Field(
        default=None,
        description="Optional manual product/nutrition data when barcode is unavailable.",
    )
    preferred_language: str = Field(
        default="en-IN",
        description="Preferred explanation language (e.g., en-IN, hi-IN, kn-IN).",
    )
    include_ai_explanation: bool = True


class VerifiedProductInfo(BaseModel):
    """Verified product metadata & raw label facts."""

    barcode: Optional[str] = None
    name: str
    brand_display: Optional[str] = None
    quantity: Optional[str] = None
    images: ProductImages = Field(default_factory=ProductImages)
    ingredients_text: Optional[str] = None
    allergens: List[str] = Field(default_factory=list)
    traces: List[str] = Field(default_factory=list)
    additives: List[str] = Field(default_factory=list)
    nutrition: NutritionInfo
    nutriscore_grade: Optional[str] = None
    nova_group: Optional[int] = None
    source: str
    source_url: Optional[str] = None


class ProductAnalyzeResponse(BaseModel):
    """Response clearly separating verified data, calculated indicators, and AI explanation."""

    verified_product_info: VerifiedProductInfo
    calculated_nutritional_indicators: NutritionalAssessment
    ai_explanation: Optional[AIProductExplanation] = None
    raw_source_meta: Dict[str, Any] = Field(default_factory=dict)
