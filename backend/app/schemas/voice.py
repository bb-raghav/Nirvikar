from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LanguageInfo(BaseModel):
    """Supported language metadata."""

    code: str
    short_code: str
    name: str
    native_name: str
    priority: bool


class TranscribeResponse(BaseModel):
    """Response schema for POST /api/voice/transcribe."""

    transcript: str
    language_code: str
    language_name: str
    model_used: str
    request_id: Optional[str] = None
    mock_mode: bool = False


class SpeakRequest(BaseModel):
    """Request schema for POST /api/voice/speak."""

    text: str = Field(..., min_length=1, max_length=2500)
    language_code: str = Field(
        default="en-IN",
        description="Target speech language (e.g., en-IN, hi-IN, kn-IN).",
    )
    speaker: Optional[str] = Field(
        default=None,
        description="Optional Sarvam Bulbul v3 speaker name (defaults to configured speaker, e.g., shubh).",
    )
    pace: float = Field(default=1.0, ge=0.5, le=2.0)


class SpeakResponse(BaseModel):
    """Response schema for POST /api/voice/speak."""

    audio_base64: str
    audio_mime_type: str = "audio/wav"
    language_code: str
    speaker: str
    model_used: str
    request_id: Optional[str] = None
    mock_mode: bool = False


class TranslateRequest(BaseModel):
    """Request schema for POST /api/voice/translate."""

    text: str = Field(..., min_length=1, max_length=5000)
    source_language_code: str = Field(default="auto")
    target_language_code: str = Field(default="hi-IN")


class TranslateResponse(BaseModel):
    """Response schema for POST /api/voice/translate."""

    translated_text: str
    source_language_code: str
    target_language_code: str
    model_used: str
    mock_mode: bool = False


class VoiceAssistantResponse(BaseModel):
    """Response schema for POST /api/assistant/voice."""

    transcript: str
    detected_language_code: str
    target_language_code: str
    assistant_text_english: Optional[str] = None
    response_text: str
    audio_base64: str
    audio_mime_type: str = "audio/wav"
    product_context: Optional[Dict[str, Any]] = None
    models_used: Dict[str, str]
    mock_mode: bool = False
