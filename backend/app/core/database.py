import logging
from typing import AsyncGenerator, Optional

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base SQLAlchemy declarative class."""


_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


def init_db_engine() -> Optional[AsyncEngine]:
    """Initialize async SQLAlchemy engine if SUPABASE_DB_URL is configured."""
    global _engine, _session_factory
    if _engine is not None:
        return _engine

    settings = get_settings()
    db_url = settings.async_database_url
    if not db_url:
        logger.info("SUPABASE_DB_URL not set; running without persistent database connection.")
        return None

    connect_args = {}
    if db_url.startswith("postgresql+asyncpg"):
        # Supabase poolers use TLS; disabling statement caching is compatible with PgBouncer.
        connect_args = {"statement_cache_size": 0}
        if "pooler.supabase.com" in db_url:
            connect_args["ssl"] = "require"

    _engine = create_async_engine(
        db_url,
        echo=settings.DEBUG and settings.APP_ENV == "development",
        pool_pre_ping=True,
        connect_args=connect_args,
    )
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    return _engine


async def create_tables() -> bool:
    """Create database tables if engine is configured and reachable."""
    engine = init_db_engine()
    if engine is None:
        return False
    try:
        # Import models so metadata is populated before create_all
        from app.models import complaint, food_rescue, government_scheme, product, trustified_product, user  # noqa: F401

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        return True
    except Exception as exc:
        logger.warning("Failed to initialize database tables: %s", exc)
        return False


async def close_db_engine() -> None:
    """Dispose the database engine on shutdown."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None


async def get_db() -> AsyncGenerator[Optional[AsyncSession], None]:
    """Yield an AsyncSession if database is configured, otherwise yield None."""
    if _session_factory is None:
        init_db_engine()
    if _session_factory is None:
        yield None
        return

    async with _session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


def is_db_configured() -> bool:
    """Return True if a database URL is configured."""
    return bool(get_settings().async_database_url)
