import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import assistant, complaints, food_rescue, products, schemes, trustified, voice
from app.core.config import get_settings
from app.core.database import close_db_engine, create_tables, is_db_configured

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize database connectivity on startup and clean up on shutdown."""
    settings = get_settings()
    settings.upload_path  # ensure upload directory exists
    if is_db_configured():
        ok = await create_tables()
        logger.info("Database table initialization: %s", "ready" if ok else "deferred/unavailable")
    else:
        logger.info("Database URL not set; running in stateless mode.")
    yield
    await close_db_engine()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Backend REST API for NIRVIKAR (निर्विकार) — Food safety, product verification, "
            "deterministic nutritional assessment, multilingual voice AI assistant (Gemini + Sarvam AI), "
            "and FSSAI complaint preparation."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    cors_kwargs = (
        {"allow_origin_regex": ".*"}
        if settings.APP_ENV == "development" or "*" in settings.cors_origins_list
        else {"allow_origins": settings.cors_origins_list}
    )

    app.add_middleware(
        CORSMiddleware,
        **cors_kwargs,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled internal error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal server error occurred."},
        )

    @app.get("/", tags=["Health"])
    async def root():
        return {
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs_url": "/docs",
            "health_url": "/health",
        }

    @app.get("/health", tags=["Health"])
    async def health_check():
        return {
            "status": "ok",
            "environment": settings.APP_ENV,
            "integrations": {
                "open_food_facts": "configured",
                "database": "configured" if is_db_configured() else "not_configured",
                "gemini": "configured" if bool(settings.GEMINI_API_KEY.strip()) else "not_configured",
                "sarvam": "configured" if bool(settings.SARVAM_API_KEY.strip()) else "not_configured",
            },
            "mock_fallback_enabled": settings.ENABLE_MOCK_FALLBACK,
        }

    app.include_router(products.router)
    app.include_router(assistant.router)
    app.include_router(voice.router)
    app.include_router(complaints.router)
    app.include_router(trustified.router)
    app.include_router(schemes.router)
    app.include_router(food_rescue.router)

    return app


app = create_app()
