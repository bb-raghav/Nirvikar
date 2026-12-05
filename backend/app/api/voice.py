from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

from app.schemas.voice import (
    LanguageInfo,
    SpeakRequest,
    SpeakResponse,
    TranscribeResponse,
    TranslateRequest,
    TranslateResponse,
)
from app.services.sarvam_service import SarvamAPIError, SarvamConfigError, SarvamService
from app.utils.languages import list_supported_languages

router = APIRouter(prefix="/api/voice", tags=["Voice & Multilingual (Sarvam AI)"])


@router.get("/languages", response_model=List[LanguageInfo])
async def get_supported_languages(
    priority_only: bool = Query(default=False, description="Return only priority languages (EN, HI, KN)"),
) -> List[LanguageInfo]:
    """List supported Indian languages for speech and translation."""
    return [
        LanguageInfo(
            code=cfg.bcp47_code,
            short_code=cfg.short_code,
            name=cfg.name,
            native_name=cfg.native_name,
            priority=cfg.priority,
        )
        for cfg in list_supported_languages(priority_only=priority_only)
    ]


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    file: UploadFile = File(..., description="Recorded audio clip (WAV, MP3, WebM, OGG, M4A)"),
    language_code: Optional[str] = Form(
        default="unknown",
        description="Expected language code (en-IN, hi-IN, kn-IN) or 'unknown' for auto-detection.",
    ),
    mode: str = Form(
        default="transcribe",
        description="Saaras v4 mode: transcribe, translate, verbatim, translit, or codemix.",
    ),
) -> TranscribeResponse:
    """Convert speech audio to text using Sarvam AI Saaras v4."""
    audio_bytes = await file.read()
    service = SarvamService()
    try:
        result = await service.transcribe(
            audio_bytes=audio_bytes,
            filename=file.filename or "audio.wav",
            content_type=file.content_type or "audio/wav",
            language_code=language_code,
            mode=mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SarvamConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return TranscribeResponse(**result)


@router.post("/speak", response_model=SpeakResponse)
async def synthesize_speech(request: SpeakRequest) -> SpeakResponse:
    """Convert text to natural speech audio (base64 WAV) using Sarvam AI Bulbul v3."""
    service = SarvamService()
    try:
        result = await service.speak(
            text=request.text,
            language_code=request.language_code,
            speaker=request.speaker,
            pace=request.pace,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SarvamConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return SpeakResponse(**result)


@router.post("/translate", response_model=TranslateResponse)
async def translate_text(request: TranslateRequest) -> TranslateResponse:
    """Translate text between supported Indian languages and English via Sarvam Mayura v1."""
    service = SarvamService()
    try:
        result = await service.translate(
            text=request.text,
            source_language_code=request.source_language_code,
            target_language_code=request.target_language_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SarvamConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SarvamAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return TranslateResponse(**result)
