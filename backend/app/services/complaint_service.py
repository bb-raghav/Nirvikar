import asyncio
import json
import logging
from typing import Dict, List, Literal, Optional, Tuple

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.complaint import (
    ComplaintAnalyzeRequest,
    ComplaintCategory,
    ComplaintDraftRequest,
    ExtractedComplaintDetails,
)
from app.services.gemini_service import AIServiceConfigError, AIServiceError
from app.utils.languages import get_language_name, normalize_language_code

logger = logging.getLogger(__name__)

CATEGORY_DISPLAY_MAP: Dict[ComplaintCategory, str] = {
    "expired_product": "Expired Food Product",
    "suspected_adulteration": "Suspected Food Adulteration",
    "contaminated_packaged_food": "Contaminated Packaged Food",
    "poor_hygiene": "Poor Hygiene at Food Establishment",
    "food_delivery_issue": "Food Delivery Quality / Safety Issue",
    "mislabeling_or_missing_fssai": "Mislabeling or Missing FSSAI Details",
    "other_food_safety_issue": "Other Food Safety Issue",
}


class _GeminiComplaintAnalysisSchema(BaseModel):
    category: ComplaintCategory
    product_name: Optional[str] = None
    brand_or_manufacturer: Optional[str] = None
    purchase_date: Optional[str] = None
    location: Optional[str] = None
    nature_of_issue: str
    incident_description: str
    batch_or_fssai_number: Optional[str] = None
    vendor_or_platform: Optional[str] = None
    follow_up_questions: List[str] = Field(default_factory=list)


class _GeminiComplaintDraftSchema(BaseModel):
    subject_line: str
    complaint_draft: str


class _GeminiEvidenceSchema(BaseModel):
    product_name: Optional[str] = None
    brand_or_manufacturer: Optional[str] = None
    purchase_date: Optional[str] = None
    batch_or_fssai_number: Optional[str] = None
    vendor_or_platform: Optional[str] = None
    visible_issue: Optional[str] = None
    confidence: Literal["high", "medium", "low", "unavailable"] = "unavailable"
    confirmation_note: str = ""


def _compute_missing_fields(details: ExtractedComplaintDetails) -> List[str]:
    missing: List[str] = []
    if not details.product_name:
        missing.append("product_name")
    if not details.brand_or_manufacturer:
        missing.append("brand_or_manufacturer")
    if not details.purchase_date:
        missing.append("purchase_date")
    if not details.location:
        missing.append("location")
    if not details.nature_of_issue:
        missing.append("nature_of_issue")
    if not details.batch_or_fssai_number:
        missing.append("batch_or_fssai_number (recommended if visible on pack)")
    return missing


def _heuristic_classify(text: str) -> ComplaintCategory:
    lower = text.lower()
    if any(k in lower for k in ["expired", "expiry", "best before", "use by", "past date"]):
        return "expired_product"
    if any(k in lower for k in ["adulterat", "fake", "starch", "urea", "detergent", "chalk", "chemical smell", "watered"]):
        return "suspected_adulteration"
    if any(k in lower for k in ["zomato", "swiggy", "delivery", "delivered", "rider", "tampered seal"]):
        return "food_delivery_issue"
    if any(k in lower for k in ["insect", "worm", "hair", "glass", "plastic", "mold", "fungus", "fungal", "spoiled", "rotten", "contaminat"]):
        return "contaminated_packaged_food"
    if any(k in lower for k in ["hygiene", "dirty", "cockroach", "rat", "kitchen", "restaurant", "dhaba", "hotel", "stall", "unclean"]):
        return "poor_hygiene"
    if any(k in lower for k in ["fssai", "label", "misleading", "no batch", "missing date"]):
        return "mislabeling_or_missing_fssai"
    return "other_food_safety_issue"


def _default_questions_for_missing(missing: List[str]) -> List[str]:
    q_map = {
        "product_name": "What is the exact product name or food item involved?",
        "brand_or_manufacturer": "What is the brand, manufacturer, or restaurant name?",
        "purchase_date": "When did you purchase or receive the food item (date and approximate time)?",
        "location": "Where was it purchased or consumed (shop/restaurant name, area, city, and state)?",
        "nature_of_issue": "What specific food safety problem did you observe?",
        "batch_or_fssai_number (recommended if visible on pack)": "Can you read the batch number, expiry date, or 14-digit FSSAI license number from the pack or bill?",
    }
    return [q_map[m] for m in missing if m in q_map]


class ComplaintService:
    """AI-assisted FSSAI complaint preparation service (never submits directly to FSSAI)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _get_client_or_mock(self) -> Optional[genai.Client]:
        key = self.settings.GEMINI_API_KEY.strip()
        if key:
            return genai.Client(api_key=key)
        if not self.settings.ENABLE_MOCK_FALLBACK:
            raise AIServiceConfigError(
                "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY in .env or set "
                "ENABLE_MOCK_FALLBACK=true for clearly labeled development mock responses."
            )
        return None

    async def analyze_evidence(
        self, content: bytes, mime_type: str, preferred_language: str = "en-IN"
    ) -> Tuple[Dict[str, Optional[str]], str, bool]:
        """Read only visible evidence details; return candidates for consumer confirmation."""
        lang_code = normalize_language_code(preferred_language)
        lang_name = get_language_name(lang_code)
        client = self._get_client_or_mock()
        if client is None:
            return ({"product_name": None, "brand_or_manufacturer": None, "purchase_date": None,
                     "batch_or_fssai_number": None, "vendor_or_platform": None, "visible_issue": None,
                     "confidence": "unavailable", "confirmation_note": "Gemini is not configured; no image details were extracted."},
                    lang_code, True)

        prompt = (
            "Inspect this consumer-provided food product photo, package, receipt, or PDF. "
            "Extract only text or facts clearly visible in the evidence. Never infer missing values, "
            "never diagnose contamination from appearance, and never treat this as proof of safety. "
            "Use null for unreadable or absent fields. Give a concise note in "
            f"{lang_name} asking the user to verify each candidate before adding it to a complaint."
        )
        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=self.settings.GEMINI_MODEL,
                contents=[prompt, types.Part.from_bytes(data=content, mime_type=mime_type)],
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json",
                    response_schema=_GeminiEvidenceSchema,
                ),
            )
            parsed = _GeminiEvidenceSchema(**json.loads(response.text))
            return parsed.model_dump(), lang_code, False
        except Exception as exc:
            logger.error("Gemini complaint evidence analysis error: %s", exc)
            raise AIServiceError("Could not read the uploaded evidence with Gemini.") from exc

    async def analyze_complaint(
        self, req: ComplaintAnalyzeRequest
    ) -> Tuple[ComplaintCategory, ExtractedComplaintDetails, List[str], List[str], str, bool]:
        """Classify complaint, extract structured details, identify missing info, and ask follow-ups."""
        lang_code = normalize_language_code(req.preferred_language)
        lang_name = get_language_name(lang_code)
        client = self._get_client_or_mock()

        if client is None:
            category = _heuristic_classify(req.description)
            details = ExtractedComplaintDetails(
                product_name=req.product_name,
                brand_or_manufacturer=req.brand_or_manufacturer,
                purchase_date=req.purchase_date,
                location=req.location,
                nature_of_issue=CATEGORY_DISPLAY_MAP[category],
                incident_description=req.description.strip(),
            )
            missing = _compute_missing_fields(details)
            questions = _default_questions_for_missing(missing)
            return category, details, missing, questions, lang_code, True

        system_instruction = (
            "You are NIRVIKAR's FSSAI Complaint Preparation Assistant in India. "
            "Extract ONLY information explicitly present in the user's description or optional structured inputs. "
            "Do NOT fabricate dates, locations, brands, or batch numbers—leave unknown fields as null. "
            "Classify into one of the exact schema categories. "
            f"Write follow_up_questions clearly in {lang_name} ({lang_code}) for any missing details needed "
            "for an FSSAI Food Safety Connect complaint."
        )

        payload = {
            "description": req.description,
            "optional_hints": {
                "product_name": req.product_name,
                "brand_or_manufacturer": req.brand_or_manufacturer,
                "purchase_date": req.purchase_date,
                "location": req.location,
            },
        }

        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=self.settings.GEMINI_MODEL,
                contents=json.dumps(payload, ensure_ascii=False),
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                    response_mime_type="application/json",
                    response_schema=_GeminiComplaintAnalysisSchema,
                ),
            )
            parsed = _GeminiComplaintAnalysisSchema(**json.loads(response.text))
        except Exception as exc:
            logger.error("Gemini complaint analysis error: %s", exc)
            raise AIServiceError("Failed to analyze complaint with Gemini.") from exc

        details = ExtractedComplaintDetails(
            product_name=parsed.product_name or req.product_name,
            brand_or_manufacturer=parsed.brand_or_manufacturer or req.brand_or_manufacturer,
            purchase_date=parsed.purchase_date or req.purchase_date,
            location=parsed.location or req.location,
            nature_of_issue=parsed.nature_of_issue,
            incident_description=parsed.incident_description or req.description.strip(),
            batch_or_fssai_number=parsed.batch_or_fssai_number,
            vendor_or_platform=parsed.vendor_or_platform,
        )
        missing = _compute_missing_fields(details)
        questions = parsed.follow_up_questions or _default_questions_for_missing(missing)
        return parsed.category, details, missing, questions, lang_code, False

    async def generate_draft(
        self, req: ComplaintDraftRequest
    ) -> Tuple[ComplaintCategory, ExtractedComplaintDetails, str, str, List[str], str, bool]:
        """Generate a structured, user-reviewable FSSAI complaint draft."""
        lang_code = normalize_language_code(req.preferred_language)
        lang_name = get_language_name(lang_code)
        category: ComplaintCategory = req.category or _heuristic_classify(req.description)

        details = ExtractedComplaintDetails(
            product_name=req.product_name,
            brand_or_manufacturer=req.brand_or_manufacturer,
            purchase_date=req.purchase_date,
            location=req.location,
            nature_of_issue=req.nature_of_issue or CATEGORY_DISPLAY_MAP[category],
            incident_description=req.description.strip(),
            batch_or_fssai_number=req.batch_or_fssai_number,
            vendor_or_platform=req.vendor_or_platform,
        )
        missing = _compute_missing_fields(details)

        client = self._get_client_or_mock()
        if client is None:
            subject = f"Food Safety Complaint Draft — {CATEGORY_DISPLAY_MAP[category]}"
            draft_lines = [
                "[DEV MOCK MODE — GEMINI_API_KEY unset]",
                "To: Food Safety Officer / FSSAI Consumer Grievance Cell",
                f"Category: {CATEGORY_DISPLAY_MAP[category]}",
                f"Product / Item: {details.product_name or '[To be filled by consumer]'}",
                f"Brand / Manufacturer: {details.brand_or_manufacturer or '[To be filled by consumer]'}",
                f"Vendor / Platform: {details.vendor_or_platform or '[To be filled if applicable]'}",
                f"Purchase Date: {details.purchase_date or '[To be filled by consumer]'}",
                f"Location: {details.location or '[To be filled by consumer]'}",
                f"Batch / FSSAI License No.: {details.batch_or_fssai_number or '[Attach photo / enter if visible]'}",
                "",
                "Incident Summary:",
                details.incident_description,
            ]
            if req.additional_details:
                draft_lines.extend(["", "Additional Details:", req.additional_details.strip()])
            draft_lines.extend(
                [
                    "",
                    "Note: Please review and verify all details above before submitting through the official FSSAI Food Safety Connect portal.",
                ]
            )
            return category, details, subject, "\n".join(draft_lines), missing, lang_code, True

        system_instruction = (
            "You are NIRVIKAR's FSSAI Complaint Drafting Assistant. "
            "Generate a clear, polite, formal, factual food safety complaint draft addressed to the "
            "FSSAI Food Safety Officer / Consumer Grievance Cell for the user to review and manually submit "
            "on the official Food Safety Connect portal. "
            "RULES:\n"
            "1. Use ONLY the facts provided. For missing fields, insert clear placeholders like [Not provided - please verify].\n"
            "2. NEVER claim the complaint has already been submitted to FSSAI.\n"
            f"3. Write the subject_line and complaint_draft in {lang_name} ({lang_code})."
        )

        payload = {
            "category": CATEGORY_DISPLAY_MAP[category],
            "details": details.model_dump(),
            "additional_details": req.additional_details,
        }

        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=self.settings.GEMINI_MODEL,
                contents=json.dumps(payload, ensure_ascii=False),
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.25,
                    response_mime_type="application/json",
                    response_schema=_GeminiComplaintDraftSchema,
                ),
            )
            parsed = _GeminiComplaintDraftSchema(**json.loads(response.text))
        except Exception as exc:
            logger.error("Gemini complaint draft error: %s", exc)
            raise AIServiceError("Failed to generate complaint draft with Gemini.") from exc

        return (
            category,
            details,
            parsed.subject_line,
            parsed.complaint_draft,
            missing,
            lang_code,
            False,
        )
