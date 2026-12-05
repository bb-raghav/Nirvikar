"""Read-only search over a locally cached Trustified catalogue."""

import json
from pathlib import Path
from typing import Any, Dict, List

from app.core.config import get_settings


class TrustifiedCatalogueUnavailable(Exception):
    """Raised when the optional Trustified product cache is not available."""


class TrustifiedService:
    def __init__(self) -> None:
        settings = get_settings()
        self.catalogue_path = Path(settings.TRUSTIFIED_DATA_PATH)

    def search(self, query: str) -> List[Dict[str, Any]]:
        """Find cached products by name or brand, case-insensitively."""
        if not self.catalogue_path.is_file():
            raise TrustifiedCatalogueUnavailable(
                "Trustified catalogue is not downloaded yet. Run scripts/extract_trustified_products.py."
            )

        try:
            products = json.loads(self.catalogue_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise TrustifiedCatalogueUnavailable("Trustified catalogue could not be read.") from exc
        if not isinstance(products, list):
            raise TrustifiedCatalogueUnavailable("Trustified catalogue has an invalid format.")

        needle = query.strip().casefold()
        results: List[Dict[str, Any]] = []
        for entry in products:
            product = entry.get("data") if isinstance(entry, dict) else None
            if not isinstance(product, dict):
                continue
            name = str(product.get("name") or "")
            brand = product.get("brand")
            brand_name = str(brand.get("name") or "") if isinstance(brand, dict) else ""
            if needle not in f"{brand_name} {name}".casefold():
                continue
            slug = product.get("slug")
            results.append(
                {
                    "name": name,
                    "brand": brand_name,
                    "reports": product.get("test_reports") or [],
                    "image_url": product.get("image_url"),
                    "source": "Trustified",
                    "source_url": f"https://trustified.in/products/{slug}" if slug else None,
                    "disclaimer": "Historical sample results only.",
                }
            )
        return results
