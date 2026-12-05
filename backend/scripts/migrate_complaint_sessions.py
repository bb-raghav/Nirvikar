"""Add persistent conversation history to existing complaint records."""

import asyncio
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings


async def main() -> None:
    url = get_settings().async_database_url
    if not url:
        raise SystemExit("SUPABASE_DB_URL must be configured and DATABASE_ENABLED=true.")
    engine = create_async_engine(
        url,
        connect_args={"statement_cache_size": 0, "ssl": "require"} if "pooler.supabase.com" in url else {},
        pool_pre_ping=True,
    )
    try:
        async with engine.begin() as connection:
            await connection.execute(text(
                "ALTER TABLE complaints ADD COLUMN IF NOT EXISTS messages JSONB NOT NULL DEFAULT '[]'::jsonb"
            ))
        print("Complaint session history is ready.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
