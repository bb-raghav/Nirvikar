from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class LanguageConfig:
    """Configuration for a supported language."""

    bcp47_code: str
    short_code: str
    name: str
    native_name: str
    default_speaker: str
    priority: bool = False


SUPPORTED_LANGUAGES: Dict[str, LanguageConfig] = {
    "en-IN": LanguageConfig(
        bcp47_code="en-IN",
        short_code="en",
        name="English",
        native_name="English",
        default_speaker="shubh",
        priority=True,
    ),
    "hi-IN": LanguageConfig(
        bcp47_code="hi-IN",
        short_code="hi",
        name="Hindi",
        native_name="हिन्दी",
        default_speaker="shubh",
        priority=True,
    ),
    "kn-IN": LanguageConfig(
        bcp47_code="kn-IN",
        short_code="kn",
        name="Kannada",
        native_name="ಕನ್ನಡ",
        default_speaker="shubh",
        priority=True,
    ),
    # Additional modular Sarvam-supported Indian languages ready for expansion
    "ta-IN": LanguageConfig(
        bcp47_code="ta-IN",
        short_code="ta",
        name="Tamil",
        native_name="தமிழ்",
        default_speaker="shubh",
        priority=False,
    ),
    "te-IN": LanguageConfig(
        bcp47_code="te-IN",
        short_code="te",
        name="Telugu",
        native_name="తెలుగు",
        default_speaker="shubh",
        priority=False,
    ),
    "ml-IN": LanguageConfig(
        bcp47_code="ml-IN",
        short_code="ml",
        name="Malayalam",
        native_name="മലയാളം",
        default_speaker="shubh",
        priority=False,
    ),
    "mr-IN": LanguageConfig(
        bcp47_code="mr-IN",
        short_code="mr",
        name="Marathi",
        native_name="मराठी",
        default_speaker="shubh",
        priority=False,
    ),
    "bn-IN": LanguageConfig(
        bcp47_code="bn-IN",
        short_code="bn",
        name="Bengali",
        native_name="বাংলা",
        default_speaker="shubh",
        priority=False,
    ),
    "gu-IN": LanguageConfig(
        bcp47_code="gu-IN",
        short_code="gu",
        name="Gujarati",
        native_name="ગુજરાતી",
        default_speaker="shubh",
        priority=False,
    ),
    "pa-IN": LanguageConfig(
        bcp47_code="pa-IN",
        short_code="pa",
        name="Punjabi",
        native_name="ਪੰਜਾਬੀ",
        default_speaker="shubh",
        priority=False,
    ),
    "od-IN": LanguageConfig(
        bcp47_code="od-IN",
        short_code="od",
        name="Odia",
        native_name="ଓଡ଼ିଆ",
        default_speaker="shubh",
        priority=False,
    ),
}

_LANGUAGE_ALIASES: Dict[str, str] = {}
for code, cfg in SUPPORTED_LANGUAGES.items():
    _LANGUAGE_ALIASES[code.lower()] = code
    _LANGUAGE_ALIASES[cfg.short_code.lower()] = code
    _LANGUAGE_ALIASES[cfg.name.lower()] = code
_LANGUAGE_ALIASES["or"] = "od-IN"
_LANGUAGE_ALIASES["oriya"] = "od-IN"
_LANGUAGE_ALIASES["en-us"] = "en-IN"
_LANGUAGE_ALIASES["en-gb"] = "en-IN"


def normalize_language_code(lang: Optional[str] = None, allow_unknown: bool = False) -> str:
    """Normalize a language name or short code into a Sarvam BCP-47 code."""
    if not lang:
        return "en-IN"
    cleaned = lang.strip().lower()
    if allow_unknown and cleaned in {"unknown", "auto"}:
        return "unknown"
    if cleaned in _LANGUAGE_ALIASES:
        return _LANGUAGE_ALIASES[cleaned]
    raise ValueError(
        f"Unsupported language '{lang}'. Supported codes: {', '.join(SUPPORTED_LANGUAGES.keys())}"
    )


def get_language_name(lang_code: str) -> str:
    """Return human-readable English name for a normalized language code."""
    if lang_code == "unknown":
        return "Auto-detected"
    cfg = SUPPORTED_LANGUAGES.get(lang_code)
    return cfg.name if cfg else lang_code


def list_supported_languages(priority_only: bool = False) -> List[LanguageConfig]:
    """Return supported language configurations."""
    langs = list(SUPPORTED_LANGUAGES.values())
    if priority_only:
        return [l for l in langs if l.priority]
    return langs
