"""Download Trustified product reports into the local ignored catalogue cache."""

import json
import time
import asyncio
import argparse
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

import httpx
import asyncpg

from app.core.config import get_settings


BASE_URL = "https://api.trustified.in/api/v1/products"
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "trustified_products.json"


async def upload_to_supabase(products: List[Dict[str, Any]]) -> None:
    """Upsert extracted product payloads into Supabase without changing API reads."""
    database_url = get_settings().async_database_url
    if not database_url:
        print("Supabase upload skipped: set SUPABASE_DB_URL in backend/.env to enable it.")
        return

    dsn = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    parsed_dsn = urlsplit(dsn)
    query = parse_qs(parsed_dsn.query)
    sslmode = query.pop("sslmode", [None])[0]
    dsn = urlunsplit(parsed_dsn._replace(query=urlencode(query, doseq=True)))
    rows = []
    for entry in products:
        data = entry.get("data") if isinstance(entry, dict) else None
        if not isinstance(data, dict) or not data.get("slug"):
            continue
        brand = data.get("brand")
        brand_name = brand.get("name", "") if isinstance(brand, dict) else str(brand or "")
        rows.append((data["slug"], str(data.get("name") or "Unknown product"), brand_name, json.dumps(data)))

    if not rows:
        print("No valid Trustified product records to upload.")
        return

    connection = await asyncpg.connect(dsn, ssl="require" if sslmode in {"require", "verify-ca", "verify-full"} else None)
    try:
        await connection.execute("""
            CREATE TABLE IF NOT EXISTS trustified_products (
                slug VARCHAR(255) PRIMARY KEY,
                name VARCHAR(500) NOT NULL,
                brand VARCHAR(255) NOT NULL DEFAULT '',
                product_data JSONB NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        await connection.executemany("""
            INSERT INTO trustified_products (slug, name, brand, product_data, updated_at)
            VALUES ($1, $2, $3, $4::jsonb, NOW())
            ON CONFLICT (slug) DO UPDATE SET
                name = EXCLUDED.name,
                brand = EXCLUDED.brand,
                product_data = EXCLUDED.product_data,
                updated_at = NOW()
        """, rows)
    finally:
        await connection.close()
    print(f"Uploaded {len(rows)} Trustified products to Supabase (table: trustified_products).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Trustified products and optionally upload them to Supabase.")
    parser.add_argument("--upload-existing", action="store_true", help="Upload the existing local JSON catalogue without contacting Trustified.")
    args = parser.parse_args()

    if args.upload_existing:
        if not OUTPUT.is_file():
            raise SystemExit(f"Local catalogue not found: {OUTPUT}")
        products = json.loads(OUTPUT.read_text(encoding="utf-8"))
        if not isinstance(products, list):
            raise SystemExit("Local catalogue must contain a JSON array.")
        asyncio.run(upload_to_supabase(products))
        return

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
    asyncio.run(upload_to_supabase(products))


if __name__ == "__main__":
    main()
