from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Single turn in conversation history."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)


class AssistantChatRequest(BaseModel):
    """Request schema for POST /api/assistant/chat."""

    message: str = Field(..., min_length=1, max_length=4000)
    barcode: Optional[str] = Field(
        default=None,
        description="Optional barcode to auto-load verified product context from Open Food Facts.",
    )
    product_context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional pre-loaded product JSON context from frontend.",
    )
    conversation_history: List[ChatMessage] = Field(default_factory=list)
    preferred_language: str = Field(
        default="en-IN",
        description="Preferred response language (e.g., en-IN, hi-IN, kn-IN, English, Hindi, Kannada).",
    )


class AssistantChatResponse(BaseModel):
    """Response schema for POST /api/assistant/chat."""

    response: str
    product_context: Optional[Dict[str, Any]] = None
    language_used: str
    language_name: str
    model_used: str
    mock_mode: bool = False
