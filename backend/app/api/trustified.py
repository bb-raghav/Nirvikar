from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.trustified_product import TrustifiedProduct
from app.services.trustified_service import (
    TrustifiedCatalogueUnavailable,
    TrustifiedService,
)

router = APIRouter(prefix="/api/trustified", tags=["Trustified Product Reports"])


@router.get("/search")
async def search_trustified_products(
    q: str = Query(..., min_length=1, max_length=120),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Search Trustified products in Supabase, falling back to the local cache."""
    if db is not None:
        needle = q.strip().casefold()
        rows = await db.execute(
            select(TrustifiedProduct).where(
                or_(
                    func.lower(TrustifiedProduct.name).contains(needle),
                    func.lower(TrustifiedProduct.brand).contains(needle),
                )
            ).limit(30)
        )
        results = []
        for row in rows.scalars().all():
            product = row.product_data or {}
            results.append({
                "name": row.name,
                "brand": row.brand,
                "reports": product.get("test_reports") or [],
                "image_url": product.get("image_url"),
                "source": "Trustified",
                "source_url": f"https://trustified.in/products/{row.slug}",
                "disclaimer": "Historical sample results only.",
            })
        return {"total": len(results), "products": results}

    try:
        results: List[Dict[str, Any]] = TrustifiedService().search(q)
    except TrustifiedCatalogueUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"total": len(results), "products": results}
