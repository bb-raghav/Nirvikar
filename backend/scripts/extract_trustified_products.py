"""Download Trustified product reports into the local ignored catalogue cache."""

import json
import time
from pathlib import Path
from typing import Any, Dict, List

import httpx


BASE_URL = "https://api.trustified.in/api/v1/products"
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "trustified_products.json"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    products: List[Dict[str, Any]] = []
    seen = set()
    if OUTPUT.exists():
        products = json.loads(OUTPUT.read_text(encoding="utf-8"))
        seen = {
            product.get("data", {}).get("slug")
            for product in products
            if isinstance(product, dict) and isinstance(product.get("data"), dict)
        }

    with httpx.Client(timeout=30.0, headers={"User-Agent": "NIRVIKAR/1.0"}) as client:
        page = 1
        while True:
            response = client.get(BASE_URL, params={"page": page, "per_page": 12})
            response.raise_for_status()
            catalogue = response.json()
            meta = catalogue["meta"]
            print(f"Page {page}/{meta['last_page']}")

            for item in catalogue["data"]:
                slug = item["slug"]
                if slug in seen:
                    continue
                time.sleep(2)
                detail_response = client.get(f"{BASE_URL}/{slug}")
                detail_response.raise_for_status()
                detail = detail_response.json()
                products.append(detail)
                seen.add(slug)
                OUTPUT.write_text(json.dumps(products, indent=2), encoding="utf-8")
                print(f"Collected {len(products)}/{meta['total']}: {item['name']}")

            if page >= meta["last_page"]:
                break
            page += 1
            time.sleep(2)

    print(f"Extraction completed: {len(products)} products saved to {OUTPUT}")


if __name__ == "__main__":
    main()
