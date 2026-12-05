import base64
import io
import logging
import wave
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.utils.languages import get_language_name, normalize_language_code

logger = logging.getLogger(__name__)


class SarvamConfigError(Exception):
    """Raised when SARVAM_API_KEY is missing and mock fallback is disabled."""


class SarvamAPIError(Exception):
    """Raised when Sarvam AI REST API returns an error."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def _generate_silent_wav_base64(duration_ms: int = 300, sample_rate: int = 16000) -> str:
    """Create a tiny valid silent WAV payload for development mock mode."""
    num_frames = int(sample_rate * duration_ms / 1000)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * num_frames)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _chunk_text(text: str, max_chars: int = 900) -> List[str]:
    """Split text into sentence-aware chunks within Sarvam API character limits."""
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: List[str] = []
    current = ""
    for sentence in cleaned.replace("\n", " \n ").split(" "):
        if len(current) + len(sentence) + 1 <= max_chars:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            if len(sentence) > max_chars:
                for idx in range(0, len(sentence), max_chars):
                    chunks.append(sentence[idx : idx + max_chars])
                current = ""
            else:
                current = sentence
    if current:
        chunks.append(current)
    return chunks


class SarvamService:
    """
    Async client for Sarvam AI Speech-to-Text (Saaras v4),
    Text-to-Speech (Bulbul v3), and Translation (Mayura v1).
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.SARVAM_BASE_URL.rstrip("/")

    def _get_api_key(self) -> Optional[str]:
        key = self.settings.SARVAM_API_KEY.strip()
        return key or None

    def _ensure_api_key_or_mock(self) -> Optional[str]:
        key = self._get_api_key()
        if key is None and not self.settings.ENABLE_MOCK_FALLBACK:
            raise SarvamConfigError(
                "SARVAM_API_KEY is not configured. Set SARVAM_API_KEY in .env or set "
                "ENABLE_MOCK_FALLBACK=true for clearly labeled development mock responses."
            )
        return key

    async def transcribe(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav",
        language_code: Optional[str] = None,
        mode: str = "transcribe",
    ) -> Dict[str, Any]:
        """Transcribe uploaded audio using Sarvam Saaras v4 (/speech-to-text)."""
        if not audio_bytes:
            raise SarvamAPIError("Uploaded audio file is empty.", status_code=400)

        norm_lang = normalize_language_code(language_code, allow_unknown=True) if language_code else "unknown"
        api_key = self._ensure_api_key_or_mock()

        if api_key is None:
            mock_lang = "en-IN" if norm_lang == "unknown" else norm_lang
            return {
                "transcript": "[DEV MOCK MODE — SARVAM_API_KEY unset] Is this packaged snack healthy for daily use?",
                "language_code": mock_lang,
                "language_name": get_language_name(mock_lang),
                "model_used": "mock-stt",
                "request_id": None,
                "mock_mode": True,
            }

        headers = {"api-subscription-key": api_key}
        files = {"file": (filename or "audio.wav", audio_bytes, content_type or "audio/wav")}
        data = {
            "model": self.settings.SARVAM_STT_MODEL,
            "mode": mode,
            "language_code": norm_lang,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{self.base_url}/speech-to-text",
                    headers=headers,
                    files=files,
                    data=data,
                )
                if resp.status_code >= 400:
                    logger.warning("Sarvam STT error %s: %s", resp.status_code, resp.text[:300])
                    raise SarvamAPIError(
                        f"Sarvam STT failed with status {resp.status_code}.",
                        status_code=502,
                    )
                payload = resp.json()
        except SarvamAPIError:
            raise
        except httpx.TimeoutException as exc:
            raise SarvamAPIError("Sarvam STT request timed out.", status_code=504) from exc
        except httpx.HTTPError as exc:
            raise SarvamAPIError("Unable to reach Sarvam STT service.", status_code=502) from exc

        transcript = (payload.get("transcript") or "").strip()
        detected = payload.get("language_code") or (
            "en-IN" if norm_lang == "unknown" else norm_lang
        )
        return {
            "transcript": transcript,
            "language_code": detected,
            "language_name": get_language_name(detected),
            "model_used": self.settings.SARVAM_STT_MODEL,
            "request_id": payload.get("request_id"),
            "mock_mode": False,
        }

    async def translate(
        self,
        text: str,
        target_language_code: str,
        source_language_code: str = "auto",
    ) -> Dict[str, Any]:
        """Translate text between supported languages using Sarvam Mayura v1 (/translate)."""
        target_norm = normalize_language_code(target_language_code)
        source_norm = (
            "auto"
            if source_language_code.strip().lower() in {"auto", "unknown"}
            else normalize_language_code(source_language_code)
        )

        if source_norm == target_norm:
            return {
                "translated_text": text,
                "source_language_code": source_norm,
                "target_language_code": target_norm,
                "model_used": "passthrough",
                "mock_mode": False,
            }

        api_key = self._ensure_api_key_or_mock()
        if api_key is None:
            return {
                "translated_text": f"[DEV MOCK TRANSLATION -> {target_norm}] {text}",
                "source_language_code": "en-IN" if source_norm == "auto" else source_norm,
                "target_language_code": target_norm,
                "model_used": "mock-translate",
                "mock_mode": True,
            }

        headers = {
            "api-subscription-key": api_key,
            "Content-Type": "application/json",
        }

        # Mayura v1 accepts up to 1,000 characters per request
        chunks = _chunk_text(text, max_chars=900)
        translated_parts: List[str] = []
        detected_source = source_norm

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                for chunk in chunks:
                    body = {
                        "input": chunk,
                        "source_language_code": source_norm,
                        "target_language_code": target_norm,
                        "model": self.settings.SARVAM_TRANSLATE_MODEL,
                        "mode": "modern-colloquial",
                    }
                    resp = await client.post(
                        f"{self.base_url}/translate",
                        headers=headers,
                        json=body,
                    )
                    if resp.status_code >= 400:
                        logger.warning(
                            "Sarvam Translate error %s: %s", resp.status_code, resp.text[:300]
                        )
                        raise SarvamAPIError(
                            f"Sarvam Translate failed with status {resp.status_code}.",
                            status_code=502,
                        )
                    payload = resp.json()
                    translated_parts.append(payload.get("translated_text", ""))
                    if payload.get("source_language_code"):
                        detected_source = payload["source_language_code"]
        except SarvamAPIError:
            raise
        except httpx.TimeoutException as exc:
            raise SarvamAPIError("Sarvam Translate request timed out.", status_code=504) from exc
        except httpx.HTTPError as exc:
            raise SarvamAPIError("Unable to reach Sarvam Translate service.", status_code=502) from exc

        return {
            "translated_text": " ".join(p.strip() for p in translated_parts if p).strip(),
            "source_language_code": detected_source,
            "target_language_code": target_norm,
            "model_used": self.settings.SARVAM_TRANSLATE_MODEL,
            "mock_mode": False,
        }

    async def speak(
        self,
        text: str,
        language_code: str = "en-IN",
        speaker: Optional[str] = None,
        pace: float = 1.0,
    ) -> Dict[str, Any]:
        """Synthesize speech audio (base64 WAV) using Sarvam Bulbul v3 (/text-to-speech)."""
        target_norm = normalize_language_code(language_code)
        chosen_speaker = (speaker or self.settings.SARVAM_TTS_SPEAKER).strip()
        api_key = self._ensure_api_key_or_mock()

        if api_key is None:
            return {
                "audio_base64": _generate_silent_wav_base64(),
                "audio_mime_type": "audio/wav",
                "language_code": target_norm,
                "speaker": chosen_speaker,
                "model_used": "mock-tts",
                "request_id": None,
                "mock_mode": True,
            }

        # Bulbul v3 REST endpoint supports up to 2,500 chars
        tts_text = text.strip()[:2400]
        headers = {
            "api-subscription-key": api_key,
            "Content-Type": "application/json",
        }
        body = {
            "text": tts_text,
            "target_language_code": target_norm,
            "speaker": chosen_speaker,
            "model": self.settings.SARVAM_TTS_MODEL,
            "pace": pace,
            "output_audio_codec": "wav",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{self.base_url}/text-to-speech",
                    headers=headers,
                    json=body,
                )
                if resp.status_code >= 400:
                    logger.warning("Sarvam TTS error %s: %s", resp.status_code, resp.text[:300])
                    raise SarvamAPIError(
                        f"Sarvam TTS failed with status {resp.status_code}.",
                        status_code=502,
                    )
                payload = resp.json()
        except SarvamAPIError:
            raise
        except httpx.TimeoutException as exc:
            raise SarvamAPIError("Sarvam TTS request timed out.", status_code=504) from exc
        except httpx.HTTPError as exc:
            raise SarvamAPIError("Unable to reach Sarvam TTS service.", status_code=502) from exc

        audios = payload.get("audios") or []
        if not audios:
            raise SarvamAPIError("Sarvam TTS returned no audio output.", status_code=502)

        return {
            "audio_base64": audios[0],
            "audio_mime_type": "audio/wav",
            "language_code": target_norm,
            "speaker": chosen_speaker,
            "model_used": self.settings.SARVAM_TTS_MODEL,
            "request_id": payload.get("request_id"),
            "mock_mode": False,
        }
