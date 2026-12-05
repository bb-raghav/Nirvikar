import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.product import ProductSearch
from app.schemas.product import (
    NormalizedProduct,
    ProductAnalyzeRequest,
    ProductAnalyzeResponse,
    ProductNutritionResponse,
    ProductSearchResponse,
    VerifiedProductInfo,
)
from app.services.gemini_service import AIServiceConfigError, AIServiceError, GeminiService
from app.services.nutrition_analyzer import NutritionAnalyzerService
from app.services.openfoodfacts import (
    OpenFoodFactsError,
    OpenFoodFactsService,
    ProductNotFoundError,
    build_manual_product,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/products", tags=["Products & Nutrition"])


async def _log_product_search(
    db: Optional[AsyncSession],
    product_name: Optional[str],
    barcode: Optional[str],
    summary: dict,
) -> None:
    """Persist lightweight product search metadata if database is configured."""
    if db is None:
        return
    try:
        record = ProductSearch(
            product_name=product_name,
            barcode=barcode,
            product_data=summary,
        )
        db.add(record)
        await db.commit()
    except Exception as exc:
        logger.warning("Could not persist product search record: %s", exc)
        await db.rollback()


@router.get("/search", response_model=ProductSearchResponse)
async def search_products(
    q: str = Query(..., min_length=1, max_length=120, description="Product name, brand, or barcode"),
    page: int = Query(default=1, ge=1, le=50),
    page_size: int = Query(default=10, ge=1, le=25),
    db: Optional[AsyncSession] = Depends(get_db),
) -> ProductSearchResponse:
    """Search food products by name, brand, or barcode via Open Food Facts."""
    service = OpenFoodFactsService()
    try:
        result = await service.search_products(q, page=page, page_size=page_size)
    except OpenFoodFactsError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    await _log_product_search(
        db=db,
        product_name=q.strip(),
        barcode=q.strip() if q.strip().isdigit() else None,
        summary={
            "query": result.query,
            "returned_count": result.returned_count,
            "total_count": result.total_count,
        },
    )
    return result


@router.post("/analyze", response_model=ProductAnalyzeResponse)
async def analyze_product(request: ProductAnalyzeRequest) -> ProductAnalyzeResponse:
    """
    Perform deterministic nutritional analysis and optional Gemini consumer explanation.
    Accepts either an Open Food Facts barcode or a manual nutrition label payload.
    """
    if not request.barcode and not request.manual_product:
        raise HTTPException(
            status_code=400,
            detail="Provide either 'barcode' or 'manual_product' to analyze a product.",
        )

    if request.manual_product is not None:
        product = build_manual_product(request.manual_product)
    else:
        off_service = OpenFoodFactsService()
        try:
            product = await off_service.get_product_by_barcode(request.barcode or "")
        except ProductNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except OpenFoodFactsError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    analyzer = NutritionAnalyzerService()
    assessment = analyzer.assess(product)

    ai_explanation = None
    if request.include_ai_explanation:
        gemini = GeminiService()
        try:
            ai_explanation = await gemini.explain_nutrition(
                product=product,
                assessment=assessment,
                preferred_language=request.preferred_language,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except AIServiceConfigError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except AIServiceError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    verified_info = VerifiedProductInfo(
        barcode=product.barcode,
        name=product.name,
        brand_display=product.brand_display,
        quantity=product.quantity,
        images=product.images,
        ingredients_text=product.ingredients_text,
        allergens=product.allergens,
        traces=product.traces,
        additives=product.additives,
        nutrition=product.nutrition,
        nutriscore_grade=product.nutriscore_grade,
        nova_group=product.nova_group,
        source=product.source,
        source_url=product.source_url,
    )

    return ProductAnalyzeResponse(
        verified_product_info=verified_info,
        calculated_nutritional_indicators=assessment,
        ai_explanation=ai_explanation,
        raw_source_meta={
            "completeness_status": product.nutrition.completeness_status,
            "available_nutrients": product.nutrition.available_nutrient_count,
            "total_tracked_nutrients": product.nutrition.total_tracked_nutrients,
        },
    )


@router.get("/{barcode}", response_model=NormalizedProduct)
async def get_product_by_barcode(
    barcode: str,
    db: Optional[AsyncSession] = Depends(get_db),
) -> NormalizedProduct:
    """Retrieve normalized product details, ingredients, allergens, and nutrition by barcode."""
    service = OpenFoodFactsService()
    try:
        product = await service.get_product_by_barcode(barcode)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OpenFoodFactsError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    await _log_product_search(
        db=db,
        product_name=product.name,
        barcode=product.barcode,
        summary={
            "name": product.name,
            "brand": product.brand_display,
            "completeness_status": product.nutrition.completeness_status,
            "nutriscore_grade": product.nutriscore_grade,
        },
    )
    return product


@router.get("/{product_id}/nutrition", response_model=ProductNutritionResponse)
async def get_product_nutrition(product_id: str) -> ProductNutritionResponse:
    """Retrieve normalized nutrition profile and deterministic rule-based indicators."""
    service = OpenFoodFactsService()
    try:
        product = await service.get_product_by_barcode(product_id)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OpenFoodFactsError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    analyzer = NutritionAnalyzerService()
    assessment = analyzer.assess(product)

    return ProductNutritionResponse(
        product_id=product.id,
        barcode=product.barcode,
        product_name=product.name,
        brand_display=product.brand_display,
        nutrition=product.nutrition,
        ingredients_text=product.ingredients_text,
        allergens=product.allergens,
        assessment=assessment,
    )
