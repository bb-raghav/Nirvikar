import asyncio
import json
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.models.government_scheme import GovernmentScheme
from app.schemas.scheme import SchemeOption, SchemeRecommendationRequest, SchemeRecommendationResponse
from app.services.gemini_service import AIServiceConfigError
from app.utils.languages import get_language_name, normalize_language_code

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/schemes", tags=["Government Scheme Discovery"])


@router.get("")
async def list_government_schemes(db: AsyncSession = Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Government scheme catalogue requires a configured database.")
    result = await db.execute(select(GovernmentScheme).order_by(GovernmentScheme.category, GovernmentScheme.name))
    return [SchemeOption.model_validate(row, from_attributes=True) for row in result.scalars().all()]


class _GeminiRecommendation(BaseModel):
    scheme_id: str
    reason: str
    eligibility_notes: str
    next_step: str


class _GeminiSchemeResult(BaseModel):
    recommendations: List[_GeminiRecommendation] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)


@router.post("/recommend", response_model=SchemeRecommendationResponse)
async def recommend_schemes(request: SchemeRecommendationRequest, db: AsyncSession = Depends(get_db)) -> SchemeRecommendationResponse:
    settings = get_settings()
    if not settings.GEMINI_API_KEY.strip():
        raise HTTPException(status_code=503, detail="Gemini is not configured. Set GEMINI_API_KEY to enable scheme recommendations.")
    try:
        lang_code = normalize_language_code(request.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if db is not None:
        result = await db.execute(select(GovernmentScheme))
        catalogue = [SchemeOption.model_validate(row, from_attributes=True).model_dump() for row in result.scalars().all()]
    else:
        catalogue = [scheme.model_dump() for scheme in request.schemes]
    if not catalogue:
        raise HTTPException(status_code=503, detail="Government scheme catalogue is empty. Seed Supabase before requesting matches.")
    allowed_ids = {scheme["id"] for scheme in catalogue}
    prompt = (
        "Help an Indian farmer discover suitable government schemes. Treat the farmer profile as user-provided claims, "
        "not verified facts. Recommend only entries from the supplied catalogue; never invent a scheme, benefit, or eligibility rule. "
        "Return at most 5 ranked recommendations. If key facts are missing, ask concise follow-up questions and mark eligibility as needing verification. "
        "Keep reasons and next steps short, practical, and in the requested language. Use only facts in the catalogue.\n\n"
        f"Language: {get_language_name(lang_code)} ({lang_code})\nFarmer profile: {request.farmer_profile}\n"
        f"Catalogue JSON: {json.dumps(catalogue, ensure_ascii=False)}"
    )
    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY.strip())
        generated = await asyncio.to_thread(
            client.models.generate_content,
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=_GeminiSchemeResult,
            ),
        )
        parsed = _GeminiSchemeResult(**json.loads(generated.text))
    except Exception as exc:
        logger.exception("Gemini scheme recommendation failed")
        raise HTTPException(status_code=502, detail="Could not get scheme recommendations from Gemini.") from exc

    valid = [
        item.model_dump()
        for item in parsed.recommendations
        if item.scheme_id in allowed_ids
    ][:5]
    return SchemeRecommendationResponse(
        recommendations=valid,
        follow_up_questions=parsed.follow_up_questions[:5],
        disclaimer="These are potential matches, not an eligibility decision. Confirm current rules with the official scheme portal.",
        model_used=settings.GEMINI_MODEL,
    )
