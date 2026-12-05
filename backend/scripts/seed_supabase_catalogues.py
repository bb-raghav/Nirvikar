"""Create catalogue tables and upsert the bundled scheme and Trustified data."""

import asyncio
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.dialects.postgresql import insert

from app.core.config import get_settings
from app.core.database import Base
from app.models.government_scheme import GovernmentScheme
from app.models.trustified_product import TrustifiedProduct

async def main() -> None:
    settings = get_settings()
    url = settings.async_database_url
    if not url:
        raise SystemExit("SUPABASE_DB_URL is not configured or DATABASE_ENABLED=false.")
    engine = create_async_engine(
        url,
        connect_args={"statement_cache_size": 0, "ssl": "require"}
        if "pooler.supabase.com" in url
        else {},
        pool_pre_ping=True,
    )
    schemes = json.loads((ROOT / "data" / "government_schemes.json").read_text(encoding="utf-8"))
    trustified = json.loads(Path(settings.TRUSTIFIED_DATA_PATH).read_text(encoding="utf-8"))
    scheme_rows = [{key: item[key] for key in ("id", "name", "category", "benefit", "eligibility", "documents", "deadline", "url")} for item in schemes]
    product_rows = []
    for entry in trustified:
        product = entry.get("data") if isinstance(entry, dict) else None
        if not isinstance(product, dict) or not product.get("slug"):
            continue
        brand = product.get("brand")
        product_rows.append({
            "slug": product["slug"],
            "name": str(product.get("name") or "Unknown product"),
            "brand": str(brand.get("name") or "") if isinstance(brand, dict) else str(brand or ""),
            "product_data": product,
        })

    try:
        async with engine.begin() as connection:
            await connection.run_sync(lambda sync: Base.metadata.create_all(sync, tables=[GovernmentScheme.__table__, TrustifiedProduct.__table__]))
            if scheme_rows:
                stmt = insert(GovernmentScheme).values(scheme_rows)
                await connection.execute(stmt.on_conflict_do_update(index_elements=[GovernmentScheme.id], set_={k: getattr(stmt.excluded, k) for k in ("name", "category", "benefit", "eligibility", "documents", "deadline", "url")}))
            for offset in range(0, len(product_rows), 50):
                batch = product_rows[offset:offset + 50]
                stmt = insert(TrustifiedProduct).values(batch)
                await connection.execute(stmt.on_conflict_do_update(index_elements=[TrustifiedProduct.slug], set_={k: getattr(stmt.excluded, k) for k in ("name", "brand", "product_data", "updated_at")}))
        print(f"Supabase catalogues populated: {len(scheme_rows)} schemes, {len(product_rows)} Trustified products.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
