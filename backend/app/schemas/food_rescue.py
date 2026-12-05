from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, field_validator


FoodStream = Literal["EDIBLE", "WASTE"]


class FoodListingCreate(BaseModel):
    food_name: str = Field(..., min_length=2, max_length=255)
    category: str = Field(..., min_length=2, max_length=100)
    quantity: Decimal = Field(..., gt=0, max_digits=12, decimal_places=3)
    unit: str = Field(..., min_length=1, max_length=40)
    prepared_at: Optional[datetime] = None
    safe_until: Optional[datetime] = None
    storage_condition: Optional[str] = Field(default=None, max_length=500)
    stream: FoodStream
    pickup_location: str = Field(..., min_length=3, max_length=500)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    image_url: Optional[HttpUrl] = None
    notes: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("food_name", "category", "unit", "pickup_location", mode="before")
    @classmethod
    def trim_required_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("storage_condition", "notes", mode="before")
    @classmethod
    def normalize_optional_text(cls, value):
        return value.strip() or None if isinstance(value, str) else value


class FoodPickupVerifyRequest(BaseModel):
    token: str = Field(..., min_length=32, max_length=128)


class DemoFoodActor(BaseModel):
    id: UUID
    name: str
    role: str
    organisation_name: Optional[str] = None
    location: Optional[str] = None
