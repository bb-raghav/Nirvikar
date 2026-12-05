import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.assistant import ChatMessage
from app.schemas.product import (
    AIProductExplanation,
    NormalizedProduct,
    NutritionalAssessment,
)
from app.utils.languages import get_language_name, normalize_language_code

logger = logging.getLogger(__name__)

_DISCLAIMER = (
    "Informational guidance only — not a medical diagnosis or certification of food safety. "
    "Always inspect the physical package label, expiry date, and FSSAI license details."
)


class AIServiceConfigError(Exception):
    """Raised when GEMINI_API_KEY is missing and mock fallback is disabled."""


class AIServiceError(Exception):
    """Raised when the external Gemini API fails."""


class _GeminiNutritionSchema(BaseModel):
    summary: str
    concerning_nutrients_explained: List[str] = Field(default_factory=list)
    positive_aspects_explained: List[str] = Field(default_factory=list)
    ingredients_explained: str
    healthier_alternative_suggestions: List[str] = Field(default_factory=list)


class GeminiService:
    """Dedicated service for Google Gemini API interactions."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _get_client(self) -> Optional[genai.Client]:
        api_key = self.settings.GEMINI_API_KEY.strip()
        if not api_key:
            return None
        return genai.Client(api_key=api_key)

    def _ensure_client_or_mock(self) -> Optional[genai.Client]:
        client = self._get_client()
        if client is None and not self.settings.ENABLE_MOCK_FALLBACK:
            raise AIServiceConfigError(
                "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in .env or set "
                "ENABLE_MOCK_FALLBACK=true for clearly labeled development mock responses."
            )
        return client

    @staticmethod
    def _build_mock_explanation(
        product: NormalizedProduct,
        assessment: NutritionalAssessment,
        lang_code: str,
    ) -> AIProductExplanation:
        concerns = [f"{c.label}: {c.reason}" for c in assessment.concerning_values]
        positives = [f"{p.label}: {p.reason}" for p in assessment.positive_attributes]

        if product.ingredients_text:
            ing_summary = (
                f"[DEV MOCK MODE] Ingredients listed on package: {product.ingredients_text[:280]}"
                + ("..." if len(product.ingredients_text) > 280 else "")
            )
        else:
            ing_summary = "[DEV MOCK MODE] Ingredient list is unavailable in the product database."

        alternatives: List[str] = []
        high_keys = {c.nutrient for c in assessment.concerning_values}
        if "total_sugar_g" in high_keys or "added_sugar_g" in high_keys:
            alternatives.append(
                "Look for unsweetened or lower-sugar alternatives, whole fruits, or roasted snacks."
            )
        if "sodium_mg" in high_keys:
            alternatives.append(
                "Consider low-sodium / lightly salted variants or freshly prepared home alternatives."
            )
        if "saturated_fat_g" in high_keys or "trans_fat_g" in high_keys:
            alternatives.append(
                "Prefer baked, roasted, or cold-pressed oil options without partially hydrogenated fats."
            )
        if not alternatives:
            alternatives.append(
                "Compare similar products in the same category and prefer shorter, whole-food ingredient lists."
            )

        return AIProductExplanation(
            summary=f"[DEV MOCK MODE — GEMINI_API_KEY unset] {assessment.overall_summary}",
            concerning_nutrients_explained=concerns,
            positive_aspects_explained=positives,
            ingredients_explained=ing_summary,
            healthier_alternative_suggestions=alternatives,
            disclaimer=_DISCLAIMER,
            language=lang_code,
            model_used="mock-deterministic-fallback",
            mock_mode=True,
        )

    async def explain_nutrition(
        self,
        product: NormalizedProduct,
        assessment: NutritionalAssessment,
        preferred_language: str = "en-IN",
    ) -> AIProductExplanation:
        """Generate a consumer-friendly explanation strictly grounded in deterministic data."""
        lang_code = normalize_language_code(preferred_language)
        lang_name = get_language_name(lang_code)

        client = self._ensure_client_or_mock()
        if client is None:
            return self._build_mock_explanation(product, assessment, lang_code)

        grounded_payload = {
            "product_name": product.name,
            "brand": product.brand_display,
            "categories": product.categories,
            "ingredients_text": product.ingredients_text or "UNAVAILABLE",
            "allergens": product.allergens,
            "nutrition_per_100g": product.nutrition.model_dump(),
            "deterministic_assessment": assessment.model_dump(),
        }

        system_instruction = (
            "You are NIRVIKAR, a food safety and nutrition literacy assistant for Indian consumers. "
            "STRICT RULES:\n"
            "1. Use ONLY the nutritional numbers and assessment status provided in the input JSON. "
            "NEVER invent, estimate, or alter nutritional values or invent a health score.\n"
            "2. If a value is marked unavailable/null, state that it is unavailable — never assume zero.\n"
            "3. Do NOT make medical diagnoses or claim a product is absolutely safe or unsafe.\n"
            "4. Explain ingredients and concerning/positive nutrients in clear, everyday language.\n"
            "5. Only suggest practical healthier alternatives when the product category/data supports it.\n"
            f"6. Respond in {lang_name} ({lang_code})."
        )

        prompt = (
            "Explain the following verified product data and deterministic nutritional assessment "
            "for a consumer:\n\n"
            f"{json.dumps(grounded_payload, ensure_ascii=False)}"
        )

        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=self.settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.3,
                    response_mime_type="application/json",
                    response_schema=_GeminiNutritionSchema,
                ),
            )
            parsed = json.loads(response.text)
            validated = _GeminiNutritionSchema(**parsed)
            return AIProductExplanation(
                summary=validated.summary,
                concerning_nutrients_explained=validated.concerning_nutrients_explained,
                positive_aspects_explained=validated.positive_aspects_explained,
                ingredients_explained=validated.ingredients_explained,
                healthier_alternative_suggestions=validated.healthier_alternative_suggestions,
                disclaimer=_DISCLAIMER,
                language=lang_code,
                model_used=self.settings.GEMINI_MODEL,
                mock_mode=False,
            )
        except Exception as exc:
            logger.error("Gemini nutrition explanation error: %s", exc)
            raise AIServiceError("Failed to generate AI nutrition explanation.") from exc

    async def chat(
        self,
        message: str,
        product_context: Optional[Dict[str, Any]] = None,
        history: Optional[List[ChatMessage]] = None,
        preferred_language: str = "en-IN",
        spoken_response: bool = False,
    ) -> Tuple[str, str, str, bool]:
        """Answer consumer questions about products, labels, ingredients, and food safety."""
        lang_code = normalize_language_code(preferred_language)
        lang_name = get_language_name(lang_code)

        client = self._ensure_client_or_mock()
        if client is None:
            ctx_note = (
                f" for '{product_context.get('name', 'selected product')}'"
                if product_context
                else ""
            )
            mock_reply = (
                f"[DEV MOCK MODE] I heard your question{ctx_note}. Add a Gemini API key for a useful answer."
                if spoken_response
                else f"[DEV MOCK MODE — GEMINI_API_KEY unset] I received your question{ctx_note}. "
                f"Add a Gemini API key for a full answer in {lang_name}."
            )
            return mock_reply, lang_code, "mock-fallback", True

        system_instruction = (
            "You are NIRVIKAR (निर्विकार), a helpful food safety and consumer awareness AI assistant in India.\n"
            "Capabilities:\n"
            "- Explain food labels, nutrition facts, ingredients, additives, and allergens in simple terms.\n"
            "- Discuss potential health considerations neutrally without giving medical diagnoses.\n"
            "- Never invent missing nutritional numbers; state when information is unavailable.\n"
            "- Answer general food safety questions (storage, adulteration signs, FSSAI license verification).\n"
            "- Guide consumers on reporting issues through the official FSSAI Food Safety Connect portal "
            "(https://foscos.fssai.gov.in) or toll-free helpline 1800-11-2100. Never claim a complaint was submitted.\n"
            f"Respond clearly and concisely in {lang_name} ({lang_code}).\n"
            + (
                "VOICE RESPONSE STYLE: Speak like a warm, capable person having a brief conversation. "
                "Answer directly in at most two short sentences, usually under 35 words. Use everyday spoken language, "
                "contractions where natural, and no headings, bullets, markdown, greetings, or repeated question. "
                "Do not sound like a script or read a list aloud. Avoid phone numbers, URLs, and long digit strings unless "
                "the user specifically asks for them. If a phone number is essential, say its digits in small natural groups, "
                "with a brief pause between groups. Preserve important safety advice and never invent facts.\n"
                if spoken_response else ""
            )
        )

        history_lines: List[str] = []
        if history:
            for turn in history[-10:]:
                speaker = "User" if turn.role == "user" else "Assistant"
                history_lines.append(f"{speaker}: {turn.content}")

        parts: List[str] = []
        if product_context:
            parts.append(
                "Verified Product Context:\n"
                + json.dumps(product_context, ensure_ascii=False, indent=2)
            )
        if history_lines:
            parts.append("Conversation History:\n" + "\n".join(history_lines))
        parts.append(f"Current User Question:\n{message}")

        full_prompt = "\n\n".join(parts)

        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=self.settings.GEMINI_MODEL,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.4,
                ),
            )
            text = (response.text or "").strip()
            if not text:
                raise AIServiceError("Gemini returned an empty response.")
            return text, lang_code, self.settings.GEMINI_MODEL, False
        except AIServiceError:
            raise
        except Exception as exc:
            logger.error("Gemini chat error: %s", exc)
            raise AIServiceError("Failed to get response from Gemini assistant.") from exc
