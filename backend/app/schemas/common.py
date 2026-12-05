from typing import Any, Optional
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Consistent error response payload."""

    detail: str
    error_code: Optional[str] = None
    extra: Optional[Any] = None
