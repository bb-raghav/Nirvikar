import pytest


@pytest.mark.asyncio
async def test_analyze_and_draft_complaint_with_db_persistence(async_db_client):
    # 1. Analyze complaint
    analyze_res = await async_db_client.post(
        "/api/complaints/analyze",
        json={
            "description": "I bought an expired milk packet yesterday from Local Mart in Bengaluru.",
            "preferred_language": "en-IN",
        },
    )
    assert analyze_res.status_code == 200
    a_data = analyze_res.json()
    assert a_data["persisted"] is True
    assert a_data["complaint_id"] is not None
    assert a_data["category"] == "expired_product"
    assert a_data["fssai_portal_guidance"]["submitted_to_fssai"] is False

    complaint_id = a_data["complaint_id"]

    # 2. Upload supporting photo
    upload_res = await async_db_client.post(
        "/api/complaints/upload",
        files=[("files", ("expiry_photo.jpg", b"\xff\xd8\xff\xe0fakejpeg", "image/jpeg"))],
        data={"complaint_id": complaint_id},
    )
    assert upload_res.status_code == 200
    u_data = upload_res.json()
    assert u_data["uploaded_count"] == 1
    assert u_data["attached_to_complaint_record"] is True

    # 3. Generate final draft
    draft_res = await async_db_client.post(
        "/api/complaints/draft",
        json={
            "complaint_id": complaint_id,
            "description": "I bought an expired milk packet yesterday from Local Mart in Bengaluru.",
            "product_name": "Fresh Milk 500ml",
            "brand_or_manufacturer": "Sample Dairy",
            "purchase_date": "2026-12-04",
            "location": "Indiranagar, Bengaluru, Karnataka",
            "preferred_language": "en-IN",
        },
    )
    assert draft_res.status_code == 200
    d_data = draft_res.json()
    assert d_data["persisted"] is True
    assert d_data["complaint_id"] == complaint_id
    assert d_data["status"] == "draft_ready_for_user_review"
    assert d_data["fssai_portal_guidance"]["submitted_to_fssai"] is False
    assert "Fresh Milk 500ml" in d_data["complaint_draft"]


def test_upload_rejects_disallowed_extension(client):
    res = client.post(
        "/api/complaints/upload",
        files=[("files", ("malware.exe", b"MZ...", "application/octet-stream"))],
    )
    assert res.status_code == 400
    assert "Unsupported file type" in res.json()["detail"]
