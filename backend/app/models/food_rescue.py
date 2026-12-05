import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class FoodListing(Base):
    __tablename__ = "food_listings"
    __table_args__ = (
        CheckConstraint("stream IN ('EDIBLE', 'WASTE')", name="ck_food_listing_stream"),
        CheckConstraint("status IN ('AVAILABLE','CLAIMED','PICKED_UP','RECOVERED','EXPIRED','CANCELLED','REQUIRES_REVIEW')", name="ck_food_listing_status"),
        CheckConstraint("quantity > 0", name="ck_food_listing_quantity_positive"),
        Index("ix_food_listings_market", "stream", "status", "safe_until"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    donor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    food_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(40), nullable=False)
    prepared_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    safe_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    storage_condition: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    stream: Mapped[str] = mapped_column(String(12), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="AVAILABLE")
    pickup_location: Mapped[str] = mapped_column(String(500), nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class FoodClaim(Base):
    __tablename__ = "food_claims"
    __table_args__ = (
        UniqueConstraint("listing_id", name="uq_food_claim_listing"),
        Index("ix_food_claims_claimant", "claimant_id", "claimed_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    listing_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("food_listings.id", ondelete="CASCADE"), nullable=False)
    claimant_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    claimed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="CLAIMED")


class PickupVerification(Base):
    __tablename__ = "food_pickup_verifications"
    __table_args__ = (UniqueConstraint("claim_id", name="uq_food_pickup_claim"), UniqueConstraint("token_hash", name="uq_food_pickup_token_hash"))

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    claim_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("food_claims.id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="ISSUED")
