import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.schemas.assistant import AssistantChatRequest, AssistantChatResponse
from app.schemas.voice import VoiceAssistantResponse
from app.services.gemini_service import AIServiceConfigError, AIServiceError, GeminiService
from app.services.openfoodfacts import (
    OpenFoodFactsError,
    OpenFoodFactsService,
    ProductNotFoundError,
)
from app.services.sarvam_service import SarvamAPIError, SarvamConfigError, SarvamService
from app.utils.languages import get_language_name, normalize_language_code

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
async def chat_with_assistant(request: AssistantChatRequest) -> AssistantChatResponse:
    """Ask the NIRVIKAR Gemini assistant about products, nutrition labels, or food safety."""
    product_context = request.product_context

    if product_context is None and request.barcode:
        off_service = OpenFoodFactsService()
        try:
            product = await off_service.get_product_by_barcode(request.barcode)
            product_context = product.model_dump()
        except ProductNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except OpenFoodFactsError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    gemini = GeminiService()
    try:
        reply, lang_code, model_used, mock_mode = await gemini.chat(
            message=request.message,
            product_context=product_context,
            history=request.conversation_history,
            preferred_language=request.preferred_language,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return AssistantChatResponse(
        response=reply,
        product_context=product_context,
        language_used=lang_code,
        language_name=get_language_name(lang_code),
        model_used=model_used,
        mock_mode=mock_mode,
    )


@router.post("/voice", response_model=VoiceAssistantResponse)
async def voice_assistant(
    file: UploadFile = File(..., description="User voice recording (WAV, MP3, WebM, OGG, M4A)"),
    source_language: Optional[str] = Form(
        default="unknown",
        description="Spoken language code (en-IN, hi-IN, kn-IN) or 'unknown' for auto-detection.",
    ),
    target_language: Optional[str] = Form(
        default=None,
        description="Desired response/speech language (defaults to detected spoken language or en-IN).",
    ),
    barcode: Optional[str] = Form(
        default=None,
        description="Optional barcode to attach verified product context.",
    ),
    product_context_json: Optional[str] = Form(
        default=None,
        description="Optional JSON string of product context.",
    ),
    speaker: Optional[str] = Form(
        default=None,
        description="Optional Sarvam Bulbul v3 speaker name.",
    ),
) -> VoiceAssistantResponse:
    """
    End-to-end multilingual voice assistant pipeline:
    1. Sarvam STT transcribes user speech.
    2. Gemini generates a grounded food-safety / nutrition response.
    3. Sarvam Mayura translates to target Indian language if needed.
    4. Sarvam Bulbul synthesizes spoken audio response.
    """
    audio_bytes = await file.read()
    sarvam = SarvamService()

    # 1. Speech-to-Text
    try:
        stt_res = await sarvam.transcribe(
            audio_bytes=audio_bytes,
            filename=file.filename or "audio.wav",
            content_type=file.content_type or "audio/wav",
            language_code=source_language,
            mode="transcribe",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SarvamConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    transcript = stt_res["transcript"]
    if not transcript:
        raise HTTPException(
            status_code=422,
            detail="Could not recognize any speech in the uploaded audio.",
        )

    detected_lang = stt_res["language_code"]
    try:
        if target_language and target_language.strip():
            resolved_target_lang = normalize_language_code(target_language)
        else:
            try:
                resolved_target_lang = normalize_language_code(detected_lang)
            except ValueError:
                resolved_target_lang = "en-IN"
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # 2. Optional Product Context
    product_context: Optional[Dict[str, Any]] = None
    if product_context_json and product_context_json.strip():
        try:
            parsed_ctx = json.loads(product_context_json)
            if isinstance(parsed_ctx, dict):
                product_context = parsed_ctx
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid product_context_json.") from exc
    elif barcode and barcode.strip():
        off_service = OpenFoodFactsService()
        try:
            product = await off_service.get_product_by_barcode(barcode.strip())
            product_context = product.model_dump()
        except ProductNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except OpenFoodFactsError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    # 3. Gemini Reasoning (in English for reliable grounding, then translated if needed)
    gemini = GeminiService()
    try:
        english_reply, _, gemini_model, gemini_mock = await gemini.chat(
            message=transcript,
            product_context=product_context,
            preferred_language="en-IN",
            spoken_response=True,
        )
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # 4. Translation via Sarvam Mayura if target language != en-IN
    final_text = english_reply
    translate_model = "not_needed"
    translate_mock = False
    if resolved_target_lang != "en-IN":
        try:
            tr_res = await sarvam.translate(
                text=english_reply,
                source_language_code="en-IN",
                target_language_code=resolved_target_lang,
            )
            final_text = tr_res["translated_text"]
            translate_model = tr_res["model_used"]
            translate_mock = tr_res["mock_mode"]
        except SarvamConfigError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except SarvamAPIError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    # 5. Text-to-Speech via Sarvam Bulbul v3
    try:
        tts_res = await sarvam.speak(
            text=final_text,
            language_code=resolved_target_lang,
            speaker=speaker,
        )
    except SarvamConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return VoiceAssistantResponse(
        transcript=transcript,
        detected_language_code=detected_lang,
        target_language_code=resolved_target_lang,
        assistant_text_english=english_reply,
        response_text=final_text,
        audio_base64=tts_res["audio_base64"],
        audio_mime_type=tts_res["audio_mime_type"],
        product_context=product_context,
        models_used={
            "stt": stt_res["model_used"],
            "llm": gemini_model,
            "translate": translate_model,
            "tts": tts_res["model_used"],
        },
        mock_mode=bool(
            stt_res["mock_mode"] or gemini_mock or translate_mock or tts_res["mock_mode"]
        ),
    )
