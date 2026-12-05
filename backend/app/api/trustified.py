from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException, Query

from app.services.trustified_service import (
    TrustifiedCatalogueUnavailable,
    TrustifiedService,
)

router = APIRouter(prefix="/api/trustified", tags=["Trustified Product Reports"])


@router.get("/search")
async def search_trustified_products(
    q: str = Query(..., min_length=1, max_length=120),
) -> Dict[str, Any]:
    """Search the optional local cache of Trustified product testing reports."""
    try:
        results: List[Dict[str, Any]] = TrustifiedService().search(q)
    except TrustifiedCatalogueUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"total": len(results), "products": results}
