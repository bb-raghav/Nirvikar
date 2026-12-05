from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest


def actor(role: str, name: str) -> dict:
    return {"X-Demo-Role": role, "X-Demo-User-Id": str(uuid4()), "X-Demo-Name": name}


def edible_payload(**overrides):
    now = datetime.now(timezone.utc)
    payload = {
        "food_name": "Surplus cooked meals",
        "category": "Cooked meals",
        "quantity": 35,
        "unit": "meals",
        "prepared_at": (now - timedelta(minutes=20)).isoformat(),
        "safe_until": (now + timedelta(hours=2)).isoformat(),
        "storage_condition": "Covered and held hot above 60 C",
        "stream": "EDIBLE",
        "pickup_location": "JP Nagar, Bengaluru",
        "notes": "Ready for pickup",
    }
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_edible_review_claim_and_single_use_pickup(async_db_client):
    donor = actor("donor", "Test Hostel")
    ngo = actor("ngo", "Test Shelter")

    review = await async_db_client.post("/api/food/listings", headers=donor, json=edible_payload(safe_until=None))
    assert review.status_code == 201
    assert review.json()["status"] == "REQUIRES_REVIEW"

    listing = await async_db_client.post("/api/food/listings", headers=donor, json=edible_payload())
    assert listing.status_code == 201
    listing_id = listing.json()["id"]

    market = await async_db_client.get("/api/food/listings", headers=ngo)
    assert [item["id"] for item in market.json()] == [listing_id]

    claimed = await async_db_client.post(f"/api/food/listings/{listing_id}/claim", headers=ngo)
    assert claimed.status_code == 201
    pass_data = claimed.json()
    assert pass_data["qr_data_uri"].startswith("data:image/svg+xml;base64,")
    assert pass_data["pickup_token"]

    verified = await async_db_client.post("/api/food/pickup/verify", headers=donor, json={"token": pass_data["pickup_token"]})
    assert verified.status_code == 200
    assert verified.json()["status"] == "PICKED_UP"

    repeated = await async_db_client.post("/api/food/pickup/verify", headers=donor, json={"token": pass_data["pickup_token"]})
    assert repeated.status_code == 409


@pytest.mark.asyncio
async def test_waste_only_reaches_recovery_partner(async_db_client):
    donor = actor("donor", "Test Market")
    ngo = actor("ngo", "Test Shelter")
    recovery = actor("recovery_partner", "Test Compost Partner")
    created = await async_db_client.post(
        "/api/food/listings",
        headers=donor,
        json=edible_payload(food_name="Spoiled produce", stream="WASTE", safe_until=None, prepared_at=None, storage_condition=None),
    )
    assert created.status_code == 201
    listing_id = created.json()["id"]

    assert (await async_db_client.get("/api/food/listings", headers=ngo)).json() == []
    recovery_market = await async_db_client.get("/api/food/listings", headers=recovery)
    assert [item["id"] for item in recovery_market.json()] == [listing_id]
    assert recovery_market.json()[0]["stream"] == "WASTE"

    denied = await async_db_client.post(f"/api/food/listings/{listing_id}/claim", headers=ngo)
    assert denied.status_code == 403
    claimed = await async_db_client.post(f"/api/food/listings/{listing_id}/claim", headers=recovery)
    assert claimed.status_code == 201
    verified = await async_db_client.post("/api/food/pickup/verify", headers=donor, json={"token": claimed.json()["pickup_token"]})
    assert verified.status_code == 200
    assert verified.json()["status"] == "RECOVERED"
