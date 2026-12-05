import base64
import hashlib
import logging
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import qrcode
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from qrcode.image.svg import SvgPathImage
from sqlalchemy import and_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.config import get_settings
from app.core.database import get_db
from app.models.food_rescue import FoodClaim, FoodListing, PickupVerification
from app.models.user import User
from app.schemas.food_rescue import FoodListingCreate, FoodPickupVerifyRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/food", tags=["Food Rescue & Recovery"])
ACTOR_ROLES = {"donor", "ngo", "recovery_partner"}
REVIEW_TERMS = (
    "spoiled", "rotten", "contaminated", "unrefrigerated", "not refrigerated",
    "no refrigeration", "left out", "room temperature", "temperature abuse",
    "unknown temperature", "unknown storage", "not sure", "unsafe", "opened package",
    "damaged packaging", "mould", "mold", "off smell", "expired",
)


async def rescue_actor(
    demo_role: Optional[str] = Header(default=None, alias="X-Demo-Role"),
    demo_user_id: Optional[str] = Header(default=None, alias="X-Demo-User-Id"),
    demo_name: Optional[str] = Header(default=None, alias="X-Demo-Name"),
    demo_location: Optional[str] = Header(default=None, alias="X-Demo-Location"),
    db: Optional[AsyncSession] = Depends(get_db),
) -> User:
    """Development persona adapter; production must be connected to real auth before enabling this API."""
    settings = get_settings()
    if settings.APP_ENV != "development" or not settings.FOOD_RESCUE_DEMO_MODE:
        raise HTTPException(status_code=401, detail="Food Rescue requires an authenticated account. Demo personas are disabled outside local development.")
    if db is None:
        raise HTTPException(status_code=503, detail="Food Rescue requires Supabase PostgreSQL.")
    if demo_role not in ACTOR_ROLES or not demo_name or len(demo_name.strip()) < 2:
        raise HTTPException(status_code=400, detail="Choose a donor, NGO/shelter, or recovery partner and enter its organisation name.")
    try:
        actor_id = uuid.UUID(demo_user_id or "")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Missing or invalid local demo identity.") from exc

    actor = await db.get(User, actor_id)
    if actor is None:
        actor = User(id=actor_id, name=demo_name.strip(), organisation_name=demo_name.strip(), role=demo_role)
        db.add(actor)
    elif actor.role != demo_role:
        raise HTTPException(status_code=403, detail="This local demo identity is assigned to a different role.")
    else:
        actor.name = demo_name.strip()
        actor.organisation_name = demo_name.strip()
    if demo_location:
        actor.location = demo_location.strip()[:255]
    await db.commit()
    await db.refresh(actor)
    return actor


def _serialize_listing(listing: FoodListing, donor: Optional[User] = None, claimant: Optional[User] = None) -> Dict[str, Any]:
    return {
        "id": str(listing.id), "donor_id": str(listing.donor_id),
        "donor_name": (donor.organisation_name or donor.name) if donor else None,
        "food_name": listing.food_name, "category": listing.category,
        "quantity": float(listing.quantity), "unit": listing.unit,
        "prepared_at": listing.prepared_at.isoformat() if listing.prepared_at else None,
        "safe_until": listing.safe_until.isoformat() if listing.safe_until else None,
        "storage_condition": listing.storage_condition, "stream": listing.stream,
        "status": listing.status, "pickup_location": listing.pickup_location,
        "latitude": listing.latitude, "longitude": listing.longitude,
        "image_url": listing.image_url, "notes": listing.notes,
        "created_at": listing.created_at.isoformat() if listing.created_at else None,
        "claimed_organization": (claimant.organisation_name or claimant.name) if claimant else None,
    }


def _qr_data_uri(token: str) -> str:
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=5, border=2)
    qr.add_data(token)
    qr.make(fit=True)
    image = qr.make_image(image_factory=SvgPathImage)
    svg = image.to_string().decode("utf-8")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _utc(value: Optional[datetime]) -> Optional[datetime]:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


async def _load_listing_rows(db: AsyncSession, query):
    donor_model = aliased(User)
    claimant_model = aliased(User)
    rows = await db.execute(
        select(FoodListing, donor_model, FoodClaim, claimant_model)
        .join(donor_model, donor_model.id == FoodListing.donor_id)
        .outerjoin(FoodClaim, FoodClaim.listing_id == FoodListing.id)
        .outerjoin(claimant_model, claimant_model.id == FoodClaim.claimant_id)
        .where(query)
        .order_by(FoodListing.created_at.desc())
    )
    return [_serialize_listing(listing, donor, claimant) for listing, donor, _, claimant in rows.all()]


@router.get("/my-listings")
async def my_food_listings(actor: User = Depends(rescue_actor), db: AsyncSession = Depends(get_db)):
    return await _load_listing_rows(db, FoodListing.donor_id == actor.id)


@router.get("/my-claims")
async def my_food_claims(actor: User = Depends(rescue_actor), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(FoodClaim, FoodListing, User)
        .join(FoodListing, FoodListing.id == FoodClaim.listing_id)
        .join(User, User.id == FoodListing.donor_id)
        .where(FoodClaim.claimant_id == actor.id)
        .order_by(FoodClaim.claimed_at.desc())
    )
    return [{"claim_id": str(claim.id), "claim_status": claim.status, "claimed_at": claim.claimed_at.isoformat(), "listing": _serialize_listing(listing, donor)} for claim, listing, donor in result.all()]


@router.get("/listings")
async def available_food_listings(
    category: Optional[str] = Query(default=None, max_length=100),
    location: Optional[str] = Query(default=None, max_length=255),
    actor: User = Depends(rescue_actor),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    await db.execute(update(FoodListing).where(FoodListing.status == "AVAILABLE", FoodListing.stream == "EDIBLE", FoodListing.safe_until <= now).values(status="EXPIRED"))
    await db.commit()
    if actor.role == "donor":
        return await _load_listing_rows(db, FoodListing.donor_id == actor.id)
    stream = "EDIBLE" if actor.role == "ngo" else "WASTE"
    filters = [FoodListing.stream == stream, FoodListing.status == "AVAILABLE"]
    if stream == "EDIBLE":
        filters.append(FoodListing.safe_until > now)
    if category:
        filters.append(FoodListing.category == category)
    if location:
        filters.append(FoodListing.pickup_location.ilike(f"%{location}%"))
    return await _load_listing_rows(db, and_(*filters))


@router.post("/listings", status_code=201)
async def create_food_listing(request: FoodListingCreate, actor: User = Depends(rescue_actor), db: AsyncSession = Depends(get_db)):
    if actor.role != "donor":
        raise HTTPException(status_code=403, detail="Only donor organisations can publish listings.")
    now = datetime.now(timezone.utc)
    if request.stream == "EDIBLE":
        prepared = request.prepared_at
        deadline = request.safe_until
        if prepared and prepared.tzinfo is None:
            prepared = prepared.replace(tzinfo=timezone.utc)
        if deadline and deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if prepared and prepared > now:
            raise HTTPException(status_code=422, detail="Preparation time cannot be in the future.")
        if deadline and deadline <= now:
            raise HTTPException(status_code=422, detail="Safe consumption deadline must be in the future.")
        if prepared and deadline and deadline <= prepared:
            raise HTTPException(status_code=422, detail="Safe consumption deadline must be after the preparation time.")
        uncertain = not prepared or not deadline or not request.storage_condition
        text = f"{request.storage_condition or ''} {request.notes or ''}".casefold()
        concerning = any(term in text for term in REVIEW_TERMS)
        status = "REQUIRES_REVIEW" if uncertain or concerning else "AVAILABLE"
    else:
        prepared = request.prepared_at
        deadline = request.safe_until
        status = "AVAILABLE"
    listing = FoodListing(
        donor_id=actor.id, food_name=request.food_name.strip(), category=request.category.strip(),
        quantity=request.quantity, unit=request.unit.strip(), prepared_at=prepared,
        safe_until=deadline, storage_condition=request.storage_condition,
        stream=request.stream, status=status, pickup_location=request.pickup_location.strip(),
        latitude=request.latitude, longitude=request.longitude,
        image_url=str(request.image_url) if request.image_url else None,
        notes=request.notes.strip() if request.notes else None,
    )
    db.add(listing)
    await db.commit()
    await db.refresh(listing)
    return _serialize_listing(listing, actor)


@router.get("/listings/{listing_id}")
async def food_listing_details(listing_id: uuid.UUID, actor: User = Depends(rescue_actor), db: AsyncSession = Depends(get_db)):
    listing = await db.get(FoodListing, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Food listing not found.")
    allowed_stream = "EDIBLE" if actor.role == "ngo" else "WASTE" if actor.role == "recovery_partner" else None
    own_claim = await db.scalar(select(FoodClaim.id).where(FoodClaim.listing_id == listing.id, FoodClaim.claimant_id == actor.id))
    marketplace_visible = listing.stream == allowed_stream and listing.status == "AVAILABLE"
    if listing.donor_id != actor.id and not own_claim and not marketplace_visible:
        raise HTTPException(status_code=404, detail="Food listing not found.")
    donor = await db.get(User, listing.donor_id)
    claim_result = await db.execute(select(FoodClaim, User).join(User, User.id == FoodClaim.claimant_id).where(FoodClaim.listing_id == listing.id))
    claim_row = claim_result.first()
    return _serialize_listing(listing, donor, claim_row[1] if claim_row else None)


@router.post("/listings/{listing_id}/claim", status_code=201)
async def claim_food_listing(listing_id: uuid.UUID, actor: User = Depends(rescue_actor), db: AsyncSession = Depends(get_db)):
    expected_role = "ngo" if actor.role == "ngo" else "recovery_partner" if actor.role == "recovery_partner" else None
    if expected_role is None:
        raise HTTPException(status_code=403, detail="Donors cannot claim marketplace listings.")
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    try:
        listing = await db.scalar(select(FoodListing).where(FoodListing.id == listing_id).with_for_update())
        if listing is None:
            raise HTTPException(status_code=404, detail="Food listing not found.")
        expected_stream = "EDIBLE" if expected_role == "ngo" else "WASTE"
        if listing.donor_id == actor.id:
            raise HTTPException(status_code=403, detail="An organisation cannot claim its own listing.")
        if listing.stream != expected_stream:
            raise HTTPException(status_code=403, detail="This listing belongs to a different recovery stream.")
        if listing.status != "AVAILABLE":
            raise HTTPException(status_code=409, detail=f"Listing is {listing.status.lower().replace('_', ' ')} and cannot be claimed.")
        if listing.stream == "EDIBLE" and (not listing.safe_until or _utc(listing.safe_until) <= datetime.now(timezone.utc)):
            listing.status = "EXPIRED"
            await db.commit()
            raise HTTPException(status_code=409, detail="The safe consumption deadline has passed.")
        listing.status = "CLAIMED"
        claim = FoodClaim(listing_id=listing.id, claimant_id=actor.id, status="CLAIMED")
        db.add(claim)
        await db.flush()
        db.add(PickupVerification(claim_id=claim.id, token_hash=token_hash, status="ISSUED"))
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="This food listing has already been claimed.") from exc
    except Exception:
        if db.in_transaction():
            await db.rollback()
        raise
    await db.refresh(claim)
    await db.refresh(listing)
    return {"claim_id": str(claim.id), "claim_status": claim.status, "listing": _serialize_listing(listing), "pickup_token": token, "qr_data_uri": _qr_data_uri(token), "note": "Keep this QR private. It contains a single-use random token and no personal information."}


@router.post("/pickup/verify")
async def verify_food_pickup(request: FoodPickupVerifyRequest, actor: User = Depends(rescue_actor), db: AsyncSession = Depends(get_db)):
    if actor.role != "donor":
        raise HTTPException(status_code=403, detail="The donor must verify the handoff at pickup.")
    digest = hashlib.sha256(request.token.encode()).hexdigest()
    verification = await db.scalar(select(PickupVerification).where(PickupVerification.token_hash == digest).with_for_update())
    if verification is None:
        raise HTTPException(status_code=404, detail="Pickup QR token is invalid.")
    if verification.verified_at is not None:
        raise HTTPException(status_code=409, detail="This pickup token has already been used.")
    claim = await db.get(FoodClaim, verification.claim_id)
    listing = await db.scalar(select(FoodListing).where(FoodListing.id == claim.listing_id).with_for_update()) if claim else None
    if claim is None or listing is None:
        raise HTTPException(status_code=404, detail="Pickup claim no longer exists.")
    if listing.donor_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the listing donor can verify this pickup.")
    if listing.status != "CLAIMED" or claim.status != "CLAIMED":
        raise HTTPException(status_code=409, detail="This claim is not awaiting pickup.")
    if listing.stream == "EDIBLE" and _utc(listing.safe_until) and _utc(listing.safe_until) <= datetime.now(timezone.utc):
        listing.status = "EXPIRED"
        claim.status = "EXPIRED"
        verification.status = "REVOKED"
        await db.commit()
        raise HTTPException(status_code=409, detail="The safe consumption deadline passed before pickup. This listing has expired.")
    terminal = "PICKED_UP" if listing.stream == "EDIBLE" else "RECOVERED"
    now = datetime.now(timezone.utc)
    verification.verified_at = now
    verification.status = "USED"
    claim.status = terminal
    listing.status = terminal
    await db.commit()
    return {"verified": True, "status": terminal, "listing_id": str(listing.id), "verified_at": now.isoformat()}


@router.post("/listings/{listing_id}/cancel")
async def cancel_food_listing(listing_id: uuid.UUID, actor: User = Depends(rescue_actor), db: AsyncSession = Depends(get_db)):
    listing = await db.scalar(select(FoodListing).where(FoodListing.id == listing_id).with_for_update())
    if listing is None or listing.donor_id != actor.id:
        raise HTTPException(status_code=404, detail="Food listing not found.")
    if listing.status not in {"AVAILABLE", "REQUIRES_REVIEW"}:
        raise HTTPException(status_code=409, detail=f"A {listing.status.lower().replace('_', ' ')} listing cannot be cancelled.")
    listing.status = "CANCELLED"
    await db.commit()
    return {"id": str(listing.id), "status": listing.status}
